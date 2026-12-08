from __future__ import annotations
import atexit
import multiprocessing
import queue
import threading
from operations.circuit_layout import (
    CircuitLayout, CircuitNode,
    GATE_W, GATE_H, LEAF_W, LEAF_H, BUBBLE_R, INVERTED,
)

_FILL = {
    "AND":  "#c8f0c8",
    "NAND": "#f0f0b8",
    "OR":   "#c8e8f8",
    "NOR":  "#f0ddf0",
    "NOT":  "#ffe8b0",
    "XOR":  "#e0d8f8",
    "XNOR": "#f8d0e0",
}
_WIRE_COLOR  = "#334"
_STROKE      = "#333"
_LEAF_FILL   = "#ddeeff"
_LEAF_STROKE = "#336"
_F_COLOR     = "#aa0000"

_viewer_lock = threading.Lock()
_viewer_process: multiprocessing.Process | None = None
_viewer_requests: multiprocessing.Queue = multiprocessing.Queue()


def show_circuit(layout: CircuitLayout, title: str) -> None:
    global _viewer_process

    _viewer_requests.put((layout, title))
    with _viewer_lock:
        if _viewer_process is None or not _viewer_process.is_alive():
            _viewer_process = multiprocessing.Process(
                target=_run_window,
                args=(_viewer_requests,),
                daemon=True,
            )
            _viewer_process.start()


def show_decoder(
    variables: list[str],
    minterms: list[int],
    title: str,
) -> None:
    global _viewer_process

    _viewer_requests.put(("decoder", variables, minterms, title))
    with _viewer_lock:
        if _viewer_process is None or not _viewer_process.is_alive():
            _viewer_process = multiprocessing.Process(
                target=_run_window,
                args=(_viewer_requests,),
                daemon=True,
            )
            _viewer_process.start()


def close_circuit_viewer(timeout: float = 2.0) -> None:
    with _viewer_lock:
        process = _viewer_process
        if process is None or not process.is_alive():
            return
        _viewer_requests.put(None)

    process.join(timeout)
    if process.is_alive():
        process.terminate()
        process.join(timeout)


atexit.register(close_circuit_viewer)


def _run_window(requests: multiprocessing.Queue) -> None:
    try:
        import tkinter as tk
        from tkinter import Canvas, Scrollbar, Frame
    except ImportError as exc:
        print(f"  [WARNING] Circuit viewer is unavailable: {exc}")
        return

    try:
        root = tk.Tk()
        root.configure(bg="#f4f4f4")

        frame = Frame(root, bg="#f4f4f4")
        frame.pack(fill=tk.BOTH, expand=True)

        hbar = Scrollbar(frame, orient=tk.HORIZONTAL)
        vbar = Scrollbar(frame, orient=tk.VERTICAL)
        canvas = Canvas(
            frame,
            bg="white",
            xscrollcommand=hbar.set,
            yscrollcommand=vbar.set,
        )
        hbar.config(command=canvas.xview)
        vbar.config(command=canvas.yview)

        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        canvas.bind("<MouseWheel>",
                    lambda e: canvas.yview_scroll(-1 * (e.delta // 120), "units"))
        canvas.bind("<Shift-MouseWheel>",
                    lambda e: canvas.xview_scroll(-1 * (e.delta // 120), "units"))

        root.protocol("WM_DELETE_WINDOW", root.destroy)

        def update_viewer() -> None:
            try:
                request = requests.get_nowait()
            except queue.Empty:
                root.after(100, update_viewer)
                return

            if request is None:
                root.destroy()
                return

            diagram = _prepare_diagram(request)
            while True:
                try:
                    request = requests.get_nowait()
                except queue.Empty:
                    break
                if request is None:
                    root.destroy()
                    return
                diagram = _prepare_diagram(request)

            kind, title, payload, width, height = diagram
            root.title(title)
            canvas_width = min(max(int(width), 400), 1400)
            canvas_height = min(max(int(height), 250), 900)
            needs_horizontal = width > 1400
            needs_vertical = height > 900
            hbar.pack_forget()
            vbar.pack_forget()
            if needs_horizontal:
                hbar.pack(side=tk.BOTTOM, fill=tk.X)
            if needs_vertical:
                vbar.pack(side=tk.RIGHT, fill=tk.Y)
            canvas.config(
                width=canvas_width,
                height=canvas_height,
                scrollregion=(0, 0, width, height),
            )
            canvas.delete("all")
            if kind == "decoder":
                _draw_decoder(canvas, payload[0], payload[1])
            else:
                _draw_all(canvas, payload)
            root.after(100, update_viewer)

        update_viewer()

        root.mainloop()
    except (tk.TclError, RuntimeError) as exc:
        print(f"  [WARNING] Could not open the circuit viewer: {exc}")


def _prepare_diagram(request):
    if request[0] == "decoder":
        _, variables, minterms, title = request
        width = 600
        height = max(400, (2 ** len(variables)) * 20 + 200)
        return "decoder", title, (variables, minterms), width, height
    layout, title = request
    return "circuit", title, layout, layout.width, layout.height


def _draw_all(canvas, layout: CircuitLayout) -> None:
    for wire in layout.wires:
        canvas.create_line(
            wire.src_x, wire.src_y,
            wire.dst_x, wire.dst_y,
            fill=_WIRE_COLOR, width=2,
        )

    for node in layout.nodes:
        if node.is_leaf:
            _draw_leaf(canvas, node)
        else:
            _draw_gate(canvas, node)
            for i, child in enumerate(node.inputs):
                px, py = node.input_port(i)
                canvas.create_oval(
                    px - 3, py - 3, px + 3, py + 3,
                    fill=_STROKE, outline="",
                )

    ox, oy = layout.root.out_x, layout.root.out_y
    fx = ox + 50
    canvas.create_line(ox, oy, fx, oy, fill=_STROKE, width=2)
    canvas.create_text(fx + 10, oy, text="F",
                       font=("Courier", 15, "bold"), fill=_F_COLOR)


def _draw_decoder(canvas, variables: list[str], minterms: list[int]) -> None:
    n = len(variables)
    num_outputs = 2 ** n
    row_h = 20
    box_x, box_y, box_w = 150, 60, 120
    box_h = num_outputs * row_h + 20

    canvas.create_text(
        20, 30, text=f"{n}-to-{num_outputs} Decoder",
        anchor="w", font=("Helvetica", 16, "bold"), fill="#222",
    )
    canvas.create_rectangle(
        box_x, box_y, box_x + box_w, box_y + box_h,
        fill="#e8f4f8", outline="#333", width=2,
    )
    canvas.create_text(
        box_x + box_w / 2, box_y - 8, text="DECODER",
        anchor="s", font=("Helvetica", 11),
    )

    for index, variable in enumerate(variables):
        y = box_y + 20 + index * 22
        canvas.create_line(60, y, box_x, y, fill="#333", width=2)
        canvas.create_text(
            50, y + 4, text=variable, anchor="e",
            font=("Courier", 12),
        )

    selected_ys = []
    for output in range(num_outputs):
        y = box_y + 10 + output * row_h
        selected = output in minterms
        color = "#c00" if selected else "#aaa"
        canvas.create_line(
            box_x + box_w, y, box_x + box_w + 80, y,
            fill=color, width=2 if selected else 1,
        )
        canvas.create_text(
            box_x + box_w + 83, y + 4, text=f"D{output}",
            anchor="w", font=("Courier", 10), fill=color,
        )
        if selected:
            selected_ys.append(y)

    if not selected_ys:
        return

    or_mid = (min(selected_ys) + max(selected_ys)) / 2
    or_bx = box_x + box_w + 110
    or_bh = max(30, len(selected_ys) * 18)
    or_by = or_mid - or_bh / 2
    for y in selected_ys:
        canvas.create_line(
            box_x + box_w + 80, y, or_bx, or_mid,
            fill="#c00", width=2,
        )
    canvas.create_rectangle(
        or_bx, or_by, or_bx + 50, or_by + or_bh,
        fill="#fff8e1", outline="#444", width=2,
    )
    canvas.create_text(
        or_bx + 25, or_mid + 5, text="OR",
        font=("Helvetica", 12, "bold"),
    )
    canvas.create_line(
        or_bx + 50, or_mid, or_bx + 90, or_mid,
        fill="#333", width=2,
    )
    canvas.create_text(
        or_bx + 95, or_mid + 5, text="F", anchor="w",
        font=("Courier", 14, "bold"), fill="#c00",
    )


def _draw_leaf(canvas, node: CircuitNode) -> None:
    gx, gy = node.x, node.y
    canvas.create_rectangle(
        gx, gy, gx + LEAF_W, gy + LEAF_H,
        fill=_LEAF_FILL, outline=_LEAF_STROKE, width=2,
    )
    canvas.create_text(
        gx + LEAF_W / 2, gy + LEAF_H / 2,
        text=node.label, font=("Courier", 12, "bold"), fill="#224",
    )
    cx = gx + LEAF_W
    cy = gy + LEAF_H / 2
    canvas.create_line(cx, cy, cx + 10, cy, fill=_WIRE_COLOR, width=2)


def _draw_gate(canvas, node: CircuitNode) -> None:
    gx, gy = node.x, node.y
    fill = _FILL.get(node.label, "#e8e8e8")
    label = node.label

    if label in ("XOR", "XNOR"):
        canvas.create_rectangle(
            gx, gy, gx + GATE_W, gy + GATE_H,
            fill=fill, outline=_STROKE, width=2,
        )
        canvas.create_line(
            gx + 4, gy + 4,
            gx + 4, gy + GATE_H - 4,
            fill=_STROKE, width=1, dash=(4, 3),
        )
    else:
        canvas.create_rectangle(
            gx, gy, gx + GATE_W, gy + GATE_H,
            fill=fill, outline=_STROKE, width=2,
        )

    canvas.create_text(
        gx + GATE_W / 2, gy + GATE_H / 2,
        text=label, font=("Helvetica", 11, "bold"), fill="#111",
    )

    if label in INVERTED:
        bx = gx + GATE_W + BUBBLE_R
        by = gy + GATE_H / 2
        canvas.create_oval(
            bx - BUBBLE_R, by - BUBBLE_R,
            bx + BUBBLE_R, by + BUBBLE_R,
            fill="white", outline=_STROKE, width=2,
        )
