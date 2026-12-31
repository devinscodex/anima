// Anima's window: menu, Windows Ink pointers, keys, file dialogs, and a zoomed
// view of an opaque RGBA picture beside a tool bar.
#define WIN32_LEAN_AND_MEAN
#define _WIN32_WINNT 0x0A00
#include <windows.h>
#include <windowsx.h>
#include <commdlg.h>
#include <shellapi.h>
#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>
#include <wchar.h>

enum { DOWN = 1, MOVE, UP, KEY, REDRAW, CLOSE, COMMAND, WHEEL };
enum { CTRL = 1, SPACE = 2 };

typedef struct {
    uint32_t kind, pressure, tool, buttons, has_pressure, key, mods;
    float x, y; // client pixels
} Event;

static HWND window;
static Event queue[4096];
static uint32_t head, tail;
static uint32_t *view;
static int view_w, view_h;

static uint32_t mods(void) {
    return (GetKeyState(VK_CONTROL) < 0 ? CTRL : 0) | (GetKeyState(VK_SPACE) < 0 ? SPACE : 0);
}

static void push(Event e) {
    if (tail - head < 4096) queue[tail++ % 4096] = e;
}

static void plain(uint32_t kind, uint32_t key) {
    Event e = {0};
    e.kind = kind, e.key = key, e.mods = mods();
    push(e);
}

static Event event_at(const POINTER_INFO *p, uint32_t kind) {
    Event e = {0};
    POINT at = p->ptPixelLocation;
    ScreenToClient(window, &at);
    e.kind = kind;
    e.x = (float)at.x, e.y = (float)at.y;
    e.buttons = (p->pointerFlags >> 4) & 0x1f;
    e.mods = mods();
    return e;
}

// Every sample since the last message, oldest first.
static void pointer(WPARAM w, uint32_t kind) {
    UINT32 id = GET_POINTERID_WPARAM(w), n = 64;
    POINTER_INPUT_TYPE type = PT_MOUSE;
    GetPointerType(id, &type);
    if (type == PT_PEN) {
        POINTER_PEN_INFO pen[64];
        if (!GetPointerPenInfoHistory(id, &n, pen)) return;
        for (UINT32 i = n > 64 ? 64 : n; i-- > 0;) {
            const POINTER_PEN_INFO *s = &pen[i];
            if (kind == MOVE && !(s->pointerInfo.pointerFlags & POINTER_FLAG_INCONTACT)) continue;
            Event e = event_at(&s->pointerInfo, kind);
            e.has_pressure = (s->penMask & PEN_MASK_PRESSURE) != 0;
            e.pressure = s->pressure;
            e.tool = (s->penFlags & (PEN_FLAG_ERASER | PEN_FLAG_INVERTED)) ? 2 : 1;
            push(e);
        }
    } else {
        POINTER_INFO p;
        if (!GetPointerInfo(id, &p)) return;
        if (kind == MOVE && !(p.pointerFlags & POINTER_FLAG_INCONTACT)) return;
        push(event_at(&p, kind));
    }
}

static LRESULT CALLBACK proc(HWND h, UINT m, WPARAM w, LPARAM l) {
    switch (m) {
    case WM_POINTERDOWN: pointer(w, DOWN); return 0;
    case WM_POINTERUPDATE: pointer(w, MOVE); return 0;
    case WM_POINTERUP: pointer(w, UP); return 0;
    case WM_POINTERCAPTURECHANGED: plain(UP, 0); return 0;
    case WM_POINTERWHEEL: {
        Event e = {0};
        POINT at = {GET_X_LPARAM(l), GET_Y_LPARAM(l)};
        ScreenToClient(h, &at);
        e.kind = WHEEL, e.x = (float)at.x, e.y = (float)at.y;
        e.key = GET_WHEEL_DELTA_WPARAM(w) > 0;
        push(e);
        return 0;
    }
    case WM_KEYDOWN: plain(KEY, (uint32_t)w); return 0;
    case WM_COMMAND: plain(COMMAND, LOWORD(w)); return 0;
    case WM_SIZE: plain(REDRAW, 0); return 0;
    case WM_PAINT: plain(REDRAW, 0); ValidateRect(h, NULL); return 0;
    case WM_CLOSE: plain(CLOSE, 0); return 0;
    case 0x02CC: return 0x00010019; // pen: no press-and-hold, flicks or tap feedback
    }
    return DefWindowProcW(h, m, w, l);
}

static void add(HMENU menu, const wchar_t *title, const wchar_t *const *items, const UINT *ids, int n) {
    HMENU sub = CreatePopupMenu();
    for (int i = 0; i < n; i++) AppendMenuW(sub, ids[i] ? MF_STRING : MF_SEPARATOR, ids[i], items[i]);
    AppendMenuW(menu, MF_POPUP, (UINT_PTR)sub, title);
}

// Command numbers are those of main.blood.
static HMENU menu_bar(void) {
    HMENU bar = CreateMenu();
    static const wchar_t *const file[] = {L"&New\tCtrl+N", L"&Open...\tCtrl+O", L"&Save\tCtrl+S", L"Save &as...", L"", L"E&xit"};
    static const UINT file_ids[] = {1, 2, 3, 4, 0, 5};
    static const wchar_t *const edit[] = {L"&Undo\tCtrl+Z", L"&Redo\tCtrl+Y", L"", L"&Clear picture"};
    static const UINT edit_ids[] = {10, 11, 0, 12};
    static const wchar_t *const look[] = {L"Zoom &in\t+", L"Zoom &out\t-", L"&Fit window\t0", L"&Actual size\t1", L"", L"&Mirror view\tM"};
    static const UINT look_ids[] = {20, 21, 22, 23, 0, 24};
    static const wchar_t *const brush[] = {L"&Brush\tB", L"&Eraser\tE", L"&Smaller\t[", L"&Larger\t]", L"", L"Soft pressure", L"Normal pressure", L"Firm pressure", L"", L"S&teady lines\tS"};
    static const UINT brush_ids[] = {30, 31, 32, 33, 0, 34, 35, 36, 0, 37};
    add(bar, L"&File", file, file_ids, 6);
    add(bar, L"&Edit", edit, edit_ids, 4);
    add(bar, L"&View", look, look_ids, 6);
    add(bar, L"&Brush", brush, brush_ids, 10);
    return bar;
}

uint32_t anima_open(void) {
    SetProcessDpiAwarenessContext(DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2);
    EnableMouseInPointer(TRUE);
    WNDCLASSW c = {0};
    c.lpfnWndProc = proc;
    c.hInstance = GetModuleHandleW(NULL);
    c.hCursor = LoadCursorW(NULL, MAKEINTRESOURCEW(32515)); // cross
    c.lpszClassName = L"anima";
    RegisterClassW(&c);
    window = CreateWindowExW(0, L"anima", L"Anima", WS_OVERLAPPEDWINDOW | WS_MAXIMIZE | WS_VISIBLE,
                             CW_USEDEFAULT, CW_USEDEFAULT, 1280, 900, NULL, menu_bar(), c.hInstance, NULL);
    return window != NULL;
}

void anima_next(Event *out) {
    MSG m;
    while (head == tail) {
        if (GetMessageW(&m, NULL, 0, 0) <= 0) { out->kind = CLOSE; return; }
        TranslateMessage(&m);
        DispatchMessageW(&m);
    }
    *out = queue[head++ % 4096];
}

void anima_client(uint32_t *w, uint32_t *h, uint32_t *dpi) {
    RECT r;
    GetClientRect(window, &r);
    *w = (uint32_t)r.right, *h = (uint32_t)r.bottom;
    *dpi = GetDpiForWindow(window);
}

static void blit(const uint32_t *rows, int stride, int x, int y, int w, int h) {
    BITMAPINFO info = {0};
    info.bmiHeader.biSize = sizeof info.bmiHeader;
    info.bmiHeader.biWidth = stride;
    info.bmiHeader.biHeight = -h;
    info.bmiHeader.biPlanes = 1;
    info.bmiHeader.biBitCount = 32;
    HDC dc = GetDC(window);
    SetDIBitsToDevice(dc, x, y, w, h, x, 0, 0, h, rows, &info, DIB_RGB_COLORS);
    ReleaseDC(window, dc);
}

static int room(int w, int h) {
    if (w == view_w && h == view_h) return 1;
    uint32_t *grown = realloc(view, (size_t)w * h * 4);
    if (!grown) return 0;
    view = grown, view_w = w, view_h = h;
    return 1;
}

// The picture from client column `left` on: column (x - left) shows picture
// column ox + (x - left) / zoom, counted from the right edge when mirrored.
// Only the client area x0..x1, y0..y1 is redrawn.
void anima_present(const uint8_t *p, size_t n, uint32_t w, uint32_t h, float zoom, float ox, float oy,
                   uint32_t mirror, uint32_t left, int32_t x0, int32_t y0, int32_t x1, int32_t y1) {
    RECT r;
    GetClientRect(window, &r);
    if (n != (size_t)w * h * 4 || r.right <= (int)left || r.bottom <= 0 || !room(r.right, r.bottom)) return;
    if (x0 < (int)left) x0 = (int)left;
    if (y0 < 0) y0 = 0;
    if (x1 > r.right) x1 = r.right;
    if (y1 > r.bottom) y1 = r.bottom;
    if (x0 >= x1 || y0 >= y1) return;
    float step = 1 / zoom, half = zoom < 1 ? step / 2 : 0; // zoomed out: average 2x2
    for (int y = y0; y < y1; y++) {
        float fy = oy + y * step;
        for (int x = x0; x < x1; x++) {
            int column = mirror ? r.right - 1 - x : x - (int)left;
            float fx = ox + column * step;
            uint32_t out = 0x505050;
            if (fx >= 0 && fy >= 0 && fx < w && fy < h) {
                uint32_t xa = (uint32_t)fx, ya = (uint32_t)fy;
                uint32_t xb = fx + half < w ? (uint32_t)(fx + half) : xa;
                uint32_t yb = fy + half < h ? (uint32_t)(fy + half) : ya;
                const uint8_t *a = p + ((size_t)ya * w + xa) * 4, *b = p + ((size_t)ya * w + xb) * 4;
                const uint8_t *c = p + ((size_t)yb * w + xa) * 4, *d = p + ((size_t)yb * w + xb) * 4;
                out = (uint32_t)((a[0] + b[0] + c[0] + d[0]) / 4) << 16 | (uint32_t)((a[1] + b[1] + c[1] + d[1]) / 4) << 8 |
                      (uint32_t)((a[2] + b[2] + c[2] + d[2]) / 4);
            }
            view[(size_t)y * view_w + x] = out;
        }
    }
    blit(view + (size_t)y0 * view_w + 0, view_w, x0, y0, x1 - x0, y1 - y0);
}

// The tool bar: an opaque RGBA strip at the left edge.
void anima_bar(const uint8_t *p, size_t n, uint32_t w, uint32_t h) {
    if (n != (size_t)w * h * 4) return;
    uint32_t *out = malloc(n);
    if (!out) return;
    for (size_t i = 0; i < (size_t)w * h; i++) out[i] = (uint32_t)p[i * 4] << 16 | (uint32_t)p[i * 4 + 1] << 8 | p[i * 4 + 2];
    blit(out, (int)w, 0, 0, (int)w, (int)h);
    free(out);
}

void anima_check(uint32_t id, uint32_t on) { CheckMenuItem(GetMenu(window), id, on ? MF_CHECKED : MF_UNCHECKED); }

static int widen(const uint8_t *text, size_t n, wchar_t *out, int room_for) {
    int chars = n ? MultiByteToWideChar(CP_UTF8, 0, (const char *)text, (int)n, out, room_for - 1) : 0;
    out[chars] = 0;
    return chars;
}

void anima_title(const uint8_t *text, size_t n) {
    wchar_t wide[512];
    widen(text, n, wide, 512);
    SetWindowTextW(window, wide);
}

// 1 yes, 2 no, 0 cancel.
uint32_t anima_ask(void) {
    int got = MessageBoxW(window, L"Save your changes first?", L"Anima", MB_YESNOCANCEL | MB_ICONWARNING);
    return got == IDYES ? 1 : got == IDNO ? 2 : 0;
}

void anima_say(const uint8_t *text, size_t n) {
    wchar_t wide[512];
    widen(text, n, wide, 512);
    MessageBoxW(window, wide, L"Anima", MB_OK | MB_ICONINFORMATION);
}

// The chosen PNG's path in UTF-8; 0 when cancelled.
uint32_t anima_pick(uint32_t save, uint8_t *out, size_t cap) {
    wchar_t path[MAX_PATH] = L"";
    OPENFILENAMEW o = {0};
    o.lStructSize = sizeof o;
    o.hwndOwner = window;
    o.lpstrFilter = L"PNG picture\0*.png\0";
    o.lpstrFile = path;
    o.nMaxFile = MAX_PATH;
    o.lpstrDefExt = L"png";
    o.Flags = OFN_NOCHANGEDIR | (save ? OFN_OVERWRITEPROMPT : OFN_FILEMUSTEXIST);
    if (!(save ? GetSaveFileNameW(&o) : GetOpenFileNameW(&o))) return 0;
    int n = WideCharToMultiByte(CP_UTF8, 0, path, -1, (char *)out, (int)cap, NULL, NULL);
    return n > 0 ? (uint32_t)n - 1 : 0;
}

// Whether the file now holds `data`, written through a temporary beside it.
uint32_t anima_write(const uint8_t *path, size_t n, const uint8_t *data, size_t size) {
    wchar_t to[MAX_PATH], part[MAX_PATH + 8];
    widen(path, n, to, MAX_PATH);
    wsprintfW(part, L"%s.part", to);
    HANDLE file = CreateFileW(part, GENERIC_WRITE, 0, NULL, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
    if (file == INVALID_HANDLE_VALUE) return 0;
    DWORD done = 0;
    BOOL ok = WriteFile(file, data, (DWORD)size, &done, NULL) && done == size;
    ok = CloseHandle(file) && ok;
    ok = ok && MoveFileExW(part, to, MOVEFILE_REPLACE_EXISTING | MOVEFILE_WRITE_THROUGH);
    if (!ok) DeleteFileW(part);
    return ok;
}

// No console window: the GUI entry point runs the program's own main.
int main(int argc, char **argv);
int WINAPI WinMain(HINSTANCE h, HINSTANCE previous, LPSTR line, int show) { return main(__argc, __argv); }
