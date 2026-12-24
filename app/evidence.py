"""Present one view of a session-local inspection at a time."""
import json
from dataclasses import dataclass
from functools import cached_property

import numpy as np
import streamlit as st
from PIL import Image

from aletheia.core.schema import ForensicResult, LoadedImage
from localization import marked_image, mask_png, pixel_mask
from viewer import png_url, viewer

MODULES = {'jpeg_struct': 'Dấu nén JPEG', 'copymove_noise': 'Sao chép và nhiễu', 'ai_deep': 'AI · RGB + SRM'}
TOOLS = {
    'fusion': ('Tổng hợp', 'layers'),
    'vung-ai': ('Vùng AI', 'select_all'),
    'tin-hieu-ai': ('Phản hồi AI', 'grain'),
    'sao-chep': ('Sao chép', 'content_copy'),
    'jpeg': ('Nén JPEG', 'grid_on'),
}
LAYERS = {
    'vung-ai': ('ai_deep', 'Vùng nghi chỉnh sửa', 'Vùng AI'),
    'tin-hieu-ai': ('ai_deep', 'Phản hồi của AI', 'Tín hiệu AI'),
    'sao-chep': ('copymove_noise', 'Dấu sao chép và nhiễu', 'Sao chép'),
    'jpeg': ('jpeg_struct', 'Dấu nén JPEG', 'Nén JPEG'),
}
EXPLANATIONS = {
    'tin-hieu-ai': 'Mạng RGB + SRM đọc màu sắc và biến thiên cục bộ. Bản đồ này giữ cả những tín hiệu dưới ngưỡng tạo mặt nạ.',
    'sao-chep': 'Bộ dò tìm những mảng lặp và sự khác biệt về nhiễu. Hoa văn lặp tự nhiên cũng có thể làm bộ dò phản hồi.',
    'jpeg': 'Bộ dò tìm các vùng có lịch sử nén khác nhau. Lưu lại ảnh cũng có thể để lại những dấu này dù nội dung không đổi.',
}
REASONS = {
    'no_jpeg_bitstream': 'Tệp này không có luồng JPEG. Hãy thử một ảnh JPEG để xem dấu nén.',
    'checkpoint_required': 'Chưa có checkpoint AI e009. Bạn vẫn có thể xem kết quả của các bộ dò cổ điển.',
    'unreadable_jpeg': 'Không đọc được cấu trúc nén JPEG.', 'too_small': 'Ảnh quá nhỏ cho bộ dò này.',
    'no_evidence': 'Không tìm được tín hiệu đủ để chấm.',
}


def score_text(score):
    return '—' if score is None else f'{score:.3f}'


@dataclass(eq=False)
class Inspection:
    name: str
    image: LoadedImage
    results: dict[str, ForensicResult]
    fused: ForensicResult
    threshold: float
    pixel_cut: float | None

    @cached_property
    def photo(self):
        # Strip metadata for display; keep the same pixel orientation as the heatmaps.
        return png_url(Image.fromarray(self.image.rgb))

    @cached_property
    def mask(self):
        heat = self.results['ai_deep'].heatmap
        if self.pixel_cut is not None and heat is not None:
            return pixel_mask(heat, self.pixel_cut)
        return None

    @property
    def verdict(self):
        if self.fused.score is None:
            return 'Không đủ bằng chứng để đưa ra nhận định'
        if self.fused.score >= self.threshold:
            return 'Có dấu hiệu chỉnh sửa — nên kiểm tra thêm'
        return 'Chưa thấy dấu hiệu vượt ngưỡng'

    def report(self):
        height, width = self.image.rgb.shape[:2]
        has_ai = self.pixel_cut is not None
        localization = None if self.mask is None else {
            'pixel_threshold': self.pixel_cut, 'selected_pixels': self.mask[1], 'total_pixels': height * width,
        }
        return json.dumps({
            'filename': self.name, 'width': width, 'height': height, 'dl_localization': localization,
            'checkpoint': 'rgb-srm-256-e009' if has_ai else None,
            'reference': 'autosplice/validation', 'configuration': 'with_ai' if has_ai else 'without_ai',
            'fusion_score': self.fused.score, 'threshold': self.threshold, 'verdict': self.verdict,
            'contributors': self.fused.details['contributors'],
            'analyzers': {key: {'score': r.score, 'status': r.details.get('status', 'ok')}
                          for key, r in self.results.items()},
        }, ensure_ascii=False, indent=2)


def _fusion(record):
    score = record.fused.score
    st.html(f'<h1>{record.verdict}</h1>')
    if score is not None:
        st.html(f'<div class="reading"><strong>Fusion {score_text(score)}</strong>'
                f'<span>Ngưỡng {score_text(record.threshold)}</span></div>'
                f'<div class="scale" aria-hidden="true"><div style="width:{score * 100}%"></div>'
                f'<i style="left:{record.threshold * 100}%"></i></div>')
    rows = []
    for key, title in MODULES.items():
        result = record.results[key]
        label = score_text(result.score)
        if result.score is None:
            label = {'no_jpeg_bitstream': 'Không có JPEG', 'checkpoint_required': 'Thiếu mô hình',
                     'too_small': 'Ảnh quá nhỏ'}.get(result.details.get('status'), 'Không có điểm')
        rows.append(f'<div><dt>{title}</dt><dd>{label}</dd></div>')
    st.html('<dl class="scores">' + ''.join(rows) + '</dl>')
    count = record.fused.details['contributors']
    st.caption(f'Fusion lấy trung bình {count}/3 bộ dò có điểm. Ngưỡng từ AutoSplice validation. '
               'Điểm không phải xác suất ảnh giả. Dưới ngưỡng không chứng minh ảnh thật.' if count else
               'Không bộ dò nào có đủ dữ liệu để chấm. Hãy thử ảnh khác.')
    st.download_button('Tải báo cáo JSON', record.report, 'aletheia-report.json', 'application/json',
                       icon=':material/download:', on_click='ignore')


def _mask_details(record, pixels):
    binary, count = record.mask
    ratio = f'{100 * count / pixels:.2f}'.replace('.', ',')
    st.html(f'<div class="area"><strong>{ratio}%</strong> diện tích ảnh</div>')
    if count:
        st.write(f'AI đánh dấu **{count:,} / {pixels:,} pixel** bằng màu hồng. Đây là vùng cần xem lại, '
                 'không phải vùng sửa đã được xác nhận.')
    else:
        st.info('Không có pixel nào đạt ngưỡng AI. Điều này không chứng minh ảnh chưa chỉnh sửa.')
    st.caption(f'Ngưỡng pixel e009: {record.pixel_cut:g}. Tỷ lệ diện tích không phải độ chính xác. '
               'Mặt nạ do AI tạo, không phải fusion.')
    st.download_button('Tải mặt nạ PNG', lambda: mask_png(binary), 'aletheia-dl-mask.png', 'image/png',
                       icon=':material/download:', on_click='ignore', type='primary',
                       help='Trắng: pixel được đánh dấu. Đen: dưới ngưỡng. Giữ nguyên kích thước ảnh.')


def show_evidence(record, tool):
    height, width = record.image.rgb.shape[:2]
    size = width, height
    with st.container(key='stage', horizontal=True):
        with st.container(key='photo'):
            picture = st.container()
        with st.container(key='inspector'):
            if tool == 'fusion':
                with picture:
                    viewer(record.name, size, record.photo, after='Đầu vào')
                _fusion(record)
                return
            key, title, label = LAYERS[tool]
            result = record.results[key]
            st.html(f'<h1>{title}</h1>')
            if result.heatmap is None or (tool == 'vung-ai' and record.mask is None):
                with picture:
                    viewer(record.name, size, record.photo, after='Đầu vào')
                st.info(REASONS.get(result.details.get('status'), 'Không có bản đồ cho ảnh này.'))
                if result.score is None:
                    st.caption('Fusion bỏ qua bộ dò không có điểm, không tính là điểm 0.')
                return
            if tool == 'vung-ai':
                overlay = marked_image(record.image.rgb, record.mask[0])
                _mask_details(record, width * height)
            else:
                opacity = Image.fromarray((result.heatmap * 192).astype(np.uint8))
                overlay = Image.composite(Image.new('RGB', size, '#ff631c'), Image.fromarray(record.image.rgb), opacity)
                st.html(f'<div class="reading">Điểm bộ dò<strong>{score_text(result.score)}</strong></div>')
                st.write(EXPLANATIONS[tool])
                st.caption('Màu cam càng đậm, phản hồi càng mạnh. Đây không phải mặt nạ xác nhận vùng sửa.')
            with picture:
                viewer(record.name, size, png_url(overlay), left=record.photo, before='Đầu vào', after=label, position=0)
