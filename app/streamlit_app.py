"""Aletheia's local, single-image forensic demo. Start with `streamlit run`."""
import json

import numpy as np
import streamlit as st
from PIL import Image

from examples import example_image
from localization import marked_image, mask_png, pixel_mask
from workbench import ROOT, MAX_DEMO_PIXELS, MAX_DEMO_SIDE, MAX_UPLOAD_BYTES, inspect_image, load_ai

LOCAL_CASES = {
    'AutoSplice · Hổ giữa cây lá (A1)': 'autosplice/manipulated/54541_1.jpg',
    'CoMoFoD · Sao chép vùng (002)': 'comofod/002_F.png',
    'CocoGlide · Inpainting (C2)': 'cocoglide/manipulated/glide_inpainting_val2017_366199_up.png',
}

MODULES = {
    'jpeg_struct': ('Dấu nén JPEG', 'Tìm khác biệt về lịch sử nén giữa các vùng.'),
    'copymove_noise': ('Sao chép & nhiễu', 'Tìm vùng lặp và sự bất nhất của nhiễu hoặc dấu cảm biến.'),
    'ai_deep': ('AI · RGB + SRM', 'Mạng epoch 9 đọc ảnh màu và biến thiên cục bộ.'),
}
REASONS = {
    'no_jpeg_bitstream': 'Ảnh không có luồng JPEG.', 'checkpoint_required': 'Chưa có checkpoint epoch 9.',
    'unreadable_jpeg': 'Không đọc được cấu trúc nén JPEG.', 'too_small': 'Ảnh quá nhỏ cho bộ dò này.',
    'no_evidence': 'Không tìm được tín hiệu đủ để chấm.',
}

st.set_page_config(page_title='Aletheia · Giám định ảnh', layout='wide')
# Only the model is shared between sessions; never put user evidence in a global cache.
get_ai = st.cache_resource(show_spinner=False)(load_ai)
get_example = st.cache_data(show_spinner=False, max_entries=2)(example_image)


def clear_result():
    st.session_state.pop('inspection_dl', None)
    st.session_state.pop('layer', None)


def score_text(score):
    return '—' if score is None else f'{score:.3f}'


def show_result(record):
    name, image, results, fused, threshold, pixel_cut = record
    has_ai = pixel_cut is not None
    st.divider()
    st.caption('02  /  KẾT QUẢ GIÁM ĐỊNH')
    if fused.score is None:
        verdict = 'Không đủ bằng chứng để đưa ra nhận định'
        st.info(verdict)
    elif fused.score >= threshold:
        verdict = 'Có dấu hiệu chỉnh sửa — nên kiểm tra thêm'
        st.warning(verdict)
    else:
        verdict = 'Chưa thấy dấu hiệu vượt ngưỡng'
        st.info(verdict + '. Kết quả này không xác nhận ảnh là thật.')
    metrics = st.columns(3)
    metrics[0].metric('Điểm fusion', score_text(fused.score))
    metrics[1].metric('Ngưỡng tham chiếu', score_text(threshold))
    metrics[2].metric('Bộ dò có điểm', f"{fused.details['contributors']} / 3")
    st.caption('Ngưỡng khóa từ validation AutoSplice, chưa hiệu chỉnh cho ảnh bất kỳ. '
               'Điểm là trung bình các bộ dò có bằng chứng, không phải xác suất ảnh giả.')
    st.subheader('Bằng chứng theo bộ dò')
    for col, (key, (title, description)) in zip(st.columns(3), MODULES.items()):
        res = results[key]
        with col.container(border=True):
            st.metric(title, score_text(res.score))
            st.caption(description if res.score is not None else REASONS.get(res.details.get('status'), 'Bộ dò không có điểm.'))
    h, w = image.rgb.shape[:2]
    dl_heat = results['ai_deep'].heatmap
    maps = [key for key in MODULES if results[key].heatmap is not None]
    localization = None
    st.subheader('Đối chiếu vùng ảnh')
    if has_ai and dl_heat is not None:
        binary, count = pixel_mask(dl_heat, pixel_cut)
        localization = {'pixel_threshold': pixel_cut, 'selected_pixels': count, 'total_pixels': h * w}
        maps.insert(0, 'dl_mask')
    else:
        st.info('Không có bản đồ DL cho ảnh này. Lớp JPEG hoặc sao chép không thay thế được mặt nạ DL.')
    if maps:
        layer = st.selectbox('Lớp bằng chứng', maps, format_func=lambda key:
                             'DL · Vùng nghi chỉnh sửa' if key == 'dl_mask' else MODULES[key][0], key='layer')
        if layer == 'dl_mask':
            overlay = marked_image(image.rgb, binary)
            caption = 'Vùng màu hồng · dự đoán của DL'
            if count:
                st.write(f'DL đánh dấu **{count:,} / {h * w:,} pixel** ({100 * count / (h * w):.2f}% diện tích ảnh).')
            else:
                st.info('Không có pixel nào đạt ngưỡng DL. Điều này không chứng minh ảnh chưa chỉnh sửa.')
        else:
            heat = results[layer].heatmap
            base = Image.fromarray(image.rgb)
            mask = Image.fromarray((heat * 192).astype(np.uint8))
            overlay = Image.composite(Image.new('RGB', base.size, (255, 99, 28)), base, mask)
            caption = 'Lớp phủ cam · ' + MODULES[layer][0]
        original, marked = st.columns(2)
        original.image(image.rgb, caption='Ảnh đầu vào · hướng lưu gốc')
        marked.image(overlay, caption=caption)
        if layer == 'dl_mask':
            st.caption(f'Hồng = điểm pixel ≥ {pixel_cut:g} (ngưỡng checkpoint). Tỷ lệ diện tích không phải độ chính xác. '
                       'Đây là vùng mô hình đề nghị xem lại, không phải vùng sửa đã được xác nhận. Fusion không sinh mặt nạ.')
            st.download_button('Tải mặt nạ DL (PNG)', data=mask_png(binary), file_name='aletheia-dl-mask.png',
                               mime='image/png', help='Trắng: được đánh dấu; đen: không đạt ngưỡng. Đúng kích thước ảnh đầu vào.')
        else:
            st.caption('Cam đậm hơn = phản hồi mạnh hơn từ bộ dò đang chọn; không phải mặt nạ xác nhận vùng sửa.')
    else:
        st.image(image.rgb, caption='Ảnh đầu vào')
        st.caption('Không có bản đồ bằng chứng cho ảnh này.')
    report = {'filename': name, 'width': w, 'height': h, 'dl_localization': localization,
              'checkpoint': 'rgb-srm-256-e009' if has_ai else None,
              'reference': 'autosplice/validation', 'configuration': 'with_ai' if has_ai else 'without_ai',
              'fusion_score': fused.score, 'threshold': threshold, 'verdict': verdict,
              'contributors': fused.details['contributors'], 'analyzers': {key: {'score': r.score,
              'status': r.details.get('status', 'ok')} for key, r in results.items()}}
    st.download_button('Tải báo cáo JSON', data=json.dumps(report, ensure_ascii=False, indent=2),
                       file_name='aletheia-report.json', mime='application/json')


st.caption('ALETHEIA   /   PHÒNG GIÁM ĐỊNH ẢNH SỐ')
st.title('Kiểm tra dấu vết chỉnh sửa')
st.write('Đối chiếu dấu nén JPEG, vùng sao chép và tín hiệu AI trên cùng một tệp ảnh.')
with st.container(border=True):
    st.caption('01  /  CHỌN BẰNG CHỨNG')
    test_root = ROOT / 'data/raw/test'
    cases = {label: test_root / sid for label, sid in LOCAL_CASES.items() if (test_root / sid).is_file()}
    sources = ['Ảnh của bạn', 'Ảnh minh họa'] + (['Ca benchmark'] if cases else [])
    source = st.radio('Nguồn ảnh', sources, horizontal=True, on_change=clear_result)
    raw = None
    if source == 'Ảnh của bạn':
        upload = st.file_uploader('Chọn ảnh JPEG hoặc PNG', type=['jpg', 'jpeg', 'png'], on_change=clear_result)
        if upload is not None:
            if upload.size > MAX_UPLOAD_BYTES:
                st.error('Tệp vượt giới hạn dung lượng cho demo.')
            else:
                raw, name = upload.getvalue(), upload.name
        st.caption(f'Một khung hình · tối đa {MAX_UPLOAD_BYTES // 2**20} MiB, {MAX_DEMO_PIXELS:,} pixel, cạnh dài nhất {MAX_DEMO_SIDE} px. Không tự thu nhỏ ảnh trước khi phân tích.')
    elif source == 'Ca benchmark':
        label = st.selectbox('Chọn bộ dữ liệu và ca minh họa', list(cases), on_change=clear_result)
        path = cases[label]
        name, raw = path.name, path.read_bytes()
        st.image(raw, width=320, caption=LOCAL_CASES[label])
        st.caption('Chấm lại từ tệp gốc trên máy; không dùng nhãn hay điểm đã lưu. Ngưỡng fusion demo luôn từ AutoSplice.')
    else:
        variant = st.selectbox('Chọn tình huống bãi xe', ['Bản gốc có xe', 'Bản đã sao chép nền để xóa xe'], on_change=clear_result)
        edited = variant.startswith('Bản đã')
        raw, name = get_example(edited), ('bai-xe-da-sua.jpg' if edited else 'bai-xe-goc.jpg')
        st.image(raw, width=320, caption='Ảnh minh họa tự dựng, không thuộc benchmark.')
        st.caption('Bộ dò chỉ nhận byte ảnh, không nhận nhãn của ví dụ.')
    pressed = st.button('Phân tích ảnh', type='primary', disabled=raw is None)

if pressed and raw is not None:
    clear_result()
    with st.spinner('Đang phân tích trên máy này…'):
        stage = st.empty()
        try:
            ai = get_ai()
            result = inspect_image(raw, ai, lambda key: stage.caption('Đang chạy: ' + MODULES[key][0]))
        except (ValueError, OSError, Image.DecompressionBombError) as exc:
            st.error(str(exc))
        else:
            st.session_state.inspection_dl = (name, *result, ai.pixel_threshold if ai is not None else None)
        finally:
            stage.empty()
if 'inspection_dl' in st.session_state:
    show_result(st.session_state.inspection_dl)
else:
    st.caption('Chọn “Ảnh minh họa” nếu chưa có tệp. Ảnh được xử lý cục bộ, không được ứng dụng ghi ra đĩa.')
