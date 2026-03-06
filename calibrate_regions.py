#!/usr/bin/env python3
import sys
from pathlib import Path
from typing import Optional, Tuple

def pick_with_tk() -> Tuple[Optional[Tuple[int, int, int, int]], Optional[Tuple[int, int]]]:
    import tkinter as tk
    from tkinter import messagebox

    class RegionCalibrator:
        def __init__(self):
            self.root = tk.Tk()
            self.root.title("wxbot calibrator")
            self.root.attributes("-fullscreen", True)
            self.root.attributes("-topmost", True)
            self.root.attributes("-alpha", 0.25)
            self.root.configure(bg="black")

            self.canvas = tk.Canvas(self.root, cursor="cross", highlightthickness=0)
            self.canvas.pack(fill=tk.BOTH, expand=True)

            self.hint = self.canvas.create_text(
                20,
                20,
                anchor="nw",
                fill="white",
                font=("Helvetica", 18, "bold"),
                text="步骤1/2：按住鼠标左键拖拽，框选聊天区域。按 ESC 取消。",
            )

            self.stage = "region"
            self.start_x = 0
            self.start_y = 0
            self.rect_id: Optional[int] = None
            self.region: Optional[Tuple[int, int, int, int]] = None
            self.input_pos: Optional[Tuple[int, int]] = None

            self.canvas.bind("<ButtonPress-1>", self.on_press)
            self.canvas.bind("<B1-Motion>", self.on_drag)
            self.canvas.bind("<ButtonRelease-1>", self.on_release)
            self.root.bind("<Escape>", self.on_escape)

        def on_escape(self, _event):
            self.region = None
            self.input_pos = None
            self.root.destroy()

        def on_press(self, event):
            if self.stage == "region":
                self.start_x = event.x
                self.start_y = event.y
                if self.rect_id is not None:
                    self.canvas.delete(self.rect_id)
                    self.rect_id = None
            elif self.stage == "input":
                self.input_pos = (int(event.x), int(event.y))
                self.root.destroy()

        def on_drag(self, event):
            if self.stage != "region":
                return
            if self.rect_id is not None:
                self.canvas.delete(self.rect_id)
            self.rect_id = self.canvas.create_rectangle(
                self.start_x,
                self.start_y,
                event.x,
                event.y,
                outline="#00FF88",
                width=2,
            )

        def on_release(self, event):
            if self.stage != "region":
                return

            x1, y1 = self.start_x, self.start_y
            x2, y2 = event.x, event.y
            left = min(x1, x2)
            top = min(y1, y2)
            width = abs(x2 - x1)
            height = abs(y2 - y1)

            if width < 20 or height < 20:
                messagebox.showwarning("区域过小", "聊天区域太小，请重新框选。")
                if self.rect_id is not None:
                    self.canvas.delete(self.rect_id)
                    self.rect_id = None
                return

            self.region = (left, top, width, height)
            confirmed = messagebox.askyesno(
                "确认聊天区域",
                f"聊天区域 = {self.region}\\n\\n是否确认？",
            )
            if not confirmed:
                self.region = None
                if self.rect_id is not None:
                    self.canvas.delete(self.rect_id)
                    self.rect_id = None
                return

            self.stage = "input"
            self.canvas.itemconfig(
                self.hint,
                text="步骤2/2：请单击输入栏中间位置（只需点击一次）。按 ESC 取消。",
            )
            if self.rect_id is not None:
                self.canvas.itemconfig(self.rect_id, outline="#FFD400")

        def run(self) -> Tuple[Optional[Tuple[int, int, int, int]], Optional[Tuple[int, int]]]:
            self.root.mainloop()
            return self.region, self.input_pos

    calibrator = RegionCalibrator()
    return calibrator.run()


def pick_with_cli() -> Tuple[Optional[Tuple[int, int, int, int]], Optional[Tuple[int, int]]]:
    try:
        import pyautogui
    except ModuleNotFoundError:
        print("[CALIBRATE][ERROR] 未找到 pyautogui，无法进行无 GUI 标定。")
        print("[CALIBRATE][ERROR] 请安装后重试：pip install pyautogui")
        return None, None

    print("[CALIBRATE] Tk 不可用，已切换到命令行标定模式。")
    print("[CALIBRATE] 按提示把鼠标移动到目标位置后，回终端按 Enter 记录坐标。")

    input("1) 移动鼠标到聊天区域左上角，然后按 Enter...")
    x1, y1 = pyautogui.position()
    print(f"   已记录左上角: ({x1}, {y1})")

    input("2) 移动鼠标到聊天区域右下角，然后按 Enter...")
    x2, y2 = pyautogui.position()
    print(f"   已记录右下角: ({x2}, {y2})")

    left = int(min(x1, x2))
    top = int(min(y1, y2))
    width = int(abs(x2 - x1))
    height = int(abs(y2 - y1))

    if width < 20 or height < 20:
        print("[CALIBRATE][ERROR] 聊天区域太小，请重试。")
        return None, None

    region = (left, top, width, height)
    print(f"[CALIBRATE] CHAT_REGION 预览: {region}")

    input("3) 移动鼠标到输入栏中间位置，然后按 Enter...")
    ix, iy = pyautogui.position()
    input_pos = (int(ix), int(iy))
    print(f"[CALIBRATE] INPUT_BOX_POS 预览: {input_pos}")

    confirm = input("确认写入 .env ? 输入 y 确认，其它键取消: ").strip().lower()
    if confirm != "y":
        return None, None

    return region, input_pos


def upsert_env(path: Path, chat_region: Tuple[int, int, int, int], input_pos: Tuple[int, int]):
    target_values = {
        "CHAT_REGION": f"{chat_region[0]},{chat_region[1]},{chat_region[2]},{chat_region[3]}",
        "INPUT_BOX_POS": f"{input_pos[0]},{input_pos[1]}",
    }

    if path.exists():
        lines = path.read_text(encoding="utf-8").splitlines()
    else:
        lines = []

    seen = set()
    updated_lines = []

    for line in lines:
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in line:
            updated_lines.append(line)
            continue

        key, _ = line.split("=", 1)
        key = key.strip()
        if key in target_values:
            updated_lines.append(f"{key}={target_values[key]}")
            seen.add(key)
        else:
            updated_lines.append(line)

    for key, value in target_values.items():
        if key not in seen:
            updated_lines.append(f"{key}={value}")

    content = "\n".join(updated_lines).rstrip() + "\n"
    path.write_text(content, encoding="utf-8")


def main():
    print("[CALIBRATE] 即将开始标定：先确定聊天区域，再确定输入栏。")
    try:
        region, input_pos = pick_with_tk()
    except ModuleNotFoundError:
        region, input_pos = pick_with_cli()

    if not region or not input_pos:
        print("[CALIBRATE] 已取消，未写入 .env")
        sys.exit(1)

    env_path = Path(__file__).resolve().parent / ".env"
    upsert_env(env_path, region, input_pos)

    print(f"[CALIBRATE] CHAT_REGION={region[0]},{region[1]},{region[2]},{region[3]}")
    print(f"[CALIBRATE] INPUT_BOX_POS={input_pos[0]},{input_pos[1]}")
    print(f"[CALIBRATE] 已写入 {env_path}")


if __name__ == "__main__":
    main()
