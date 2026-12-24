"""Pairs shown to the audience. Only the selected file goes to the analyzers."""
from dataclasses import dataclass
from pathlib import Path

from examples import example_image
from workbench import ROOT

TEST = ROOT / 'data/raw/test'


@dataclass(frozen=True)
class Demo:
    title: str
    source: str
    question: str
    prompt: str
    tool: str
    action: str
    split: int
    edited: Path | None = None
    original: Path | None = None

    def available(self, original=False):
        path = self.original if original else self.edited
        return path is None or path.is_file()

    def read(self, original=False):
        path = self.original if original else self.edited
        if path is None:
            return ('bai-xe-goc.jpg' if original else 'bai-xe-da-sua.jpg'), example_image(not original)
        return path.name, path.read_bytes()


DEMOS = {
    'ho': Demo(
        'Hổ giữa cây lá', 'AutoSplice · A1', 'Con hổ thứ hai đã đi đâu?',
        'Kéo vạch để tìm con hổ bị xóa. Liệu AI có khoanh đúng vùng được vẽ lại giữa những tán lá?',
        'vung-ai', 'Định vị bằng AI', 64,
        TEST / 'autosplice/manipulated/54541_1.jpg', TEST / 'autosplice/authentic/54541.jpg',
    ),
    'bai-xe': Demo(
        'Bãi xe trống', 'Ảnh minh họa', 'Chiếc xe đỏ biến mất thế nào?',
        'Nền từ ô đỗ bên trái được chép đè lên chiếc xe. Khi gộp điểm của các bộ dò, bản sửa có vượt ngưỡng cảnh báo không?',
        'fusion', 'Xem điểm fusion', 72,
    ),
    'san-xe': Demo(
        'Sân lát gạch', 'CoMoFoD · 002', 'Mảng gạch nào đã bị sao chép?',
        'Kéo vạch qua mép phải sân để tìm cây cột bị che. Bộ dò có chú ý đến đúng mảng gạch đó không?',
        'sao-chep', 'Tìm dấu sao chép', 74, TEST / 'comofod/002_F.png', TEST / 'comofod/002_O.png',
    ),
    'meo': Demo(
        'Mèo dưới chăn', 'CocoGlide · C2', 'AI chú ý đến phần nào của ảnh?',
        'Phần chăn bên dưới chú mèo đã được vẽ lại. Xem cường độ phản hồi của AI trước khi áp ngưỡng để tạo mặt nạ.',
        'tin-hieu-ai', 'Xem phản hồi AI', 34,
        TEST / 'cocoglide/manipulated/glide_inpainting_val2017_366199_up.png',
        TEST / 'cocoglide/authentic/bed_366199.png',
    ),
}
