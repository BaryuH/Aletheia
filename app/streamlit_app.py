"""Run with streamlit run app/streamlit_app.py. One case and one tool per page."""
from html import escape
from io import BytesIO
from pathlib import Path
from time import monotonic, sleep
from uuid import uuid4

import streamlit as st
from PIL import Image, ImageOps

from demos import DEMOS
from evidence import TOOLS, Inspection, show_evidence
from viewer import photo_url, viewer
from workbench import MAX_DEMO_PIXELS, MAX_DEMO_SIDE, MAX_UPLOAD_BYTES, inspect_image, load_ai

HERE = Path(__file__).parent
SCAN_SECONDS = 2.5
# Completed work at the start of each step: prepare, JPEG, five copy/noise methods, AI.
SCAN_STEPS = {
    'prepare': (0, 'Đang chuẩn bị bộ dò…'),
    'jpeg_struct': (13, 'Đang kiểm tra dấu nén JPEG…'),
    'copymove_noise': (25, 'Đang tìm dấu sao chép…'),
    'block_dct': (25, 'Đang so sánh các khối ảnh…'),
    'patchmatch': (38, 'Đang tìm các vùng giống nhau…'),
    'keypoint_ransac': (50, 'Đang đối chiếu các điểm đặc trưng…'),
    'dwt_noise': (63, 'Đang kiểm tra độ nhiễu…'),
    'cfa': (75, 'Đang kiểm tra dấu vết cảm biến…'),
    'ai_deep': (88, 'Đang kiểm tra ảnh bằng AI…'),
    'ready': (100, 'Đang mở kết quả…'),
}

st.set_page_config(page_title='Aletheia · Giám định ảnh', page_icon=':material/center_focus_strong:', layout='wide')
get_ai = st.cache_resource(show_spinner=False)(load_ai)


@st.cache_data(show_spinner=False, max_entries=len(DEMOS))
def thumbnail(slug):
    # Only bundled/demo files, never uploaded evidence.
    demo = DEMOS[slug]
    _, raw = demo.read(original=demo.available(original=True))
    with Image.open(BytesIO(raw)) as image, BytesIO() as buf:
        ImageOps.fit(image.convert('RGB'), (160, 120)).save(buf, format='JPEG', quality=86)
        return photo_url(buf.getvalue())


def header(personal, selected):
    with st.container(key='masthead', horizontal=True):
        st.html('<div class="brand">Aletheia</div>')
        with st.container(horizontal=True, key='personal' if personal else 'library', gap='xsmall'):
            st.page_link(demo_pages.get(selected, home), label='Thư viện demo', icon=':material/photo_library:')
            st.page_link(upload_page, label='Ảnh của bạn', icon=':material/upload:')
        st.html('<div class="privacy">Xử lý cục bộ</div>')


def filmstrip(slug):
    if len(demo_pages) < 2:
        return
    st.html('<h2 class="choose">Chọn tình huống</h2>')
    with st.container(horizontal=True, key='filmstrip', gap='small'):
        for key, page in demo_pages.items():
            demo = DEMOS[key]
            with st.container(key=f'pick-{key}'):
                try:
                    thumb = thumbnail(key)
                except (OSError, Image.DecompressionBombError):
                    thumb = None
                if thumb:
                    st.html(f'<style>.st-key-pick-{key} a::before {{background-image:url({thumb})}}</style>')
                st.page_link(page, label=f'**{demo.title}**  \n{demo.source}', width='stretch', disabled=key == slug)


def preview(slug):
    demo = DEMOS[slug]
    original = demo.available(original=True)
    try:
        _, edited = demo.read()
        with Image.open(BytesIO(edited)) as image:
            size, fmt = image.size, image.format
        before = photo_url(demo.read(original=True)[1]) if original else None
    except (OSError, Image.DecompressionBombError):
        st.error('Không đọc được ảnh minh họa trên máy. Hãy chọn tình huống khác hoặc dùng ảnh của bạn.')
    else:
        with st.container(horizontal=True, key='stage'):
            with st.container(key='photo'):
                viewer(demo.title, size, photo_url(edited), left=before, position=demo.split)
            with st.container(key='story'):
                st.html(f'<h1>{demo.question}</h1><p class="prompt">{demo.prompt}</p>'
                        f'<p class="source">Bản đã sửa · {demo.source} · {fmt} · {size[0]} × {size[1]} px</p>')
                with st.container(key='launch'):
                    st.page_link(tool_pages[demo.tool], label=demo.action, icon=f':material/{TOOLS[demo.tool][1]}:',
                                 query_params={'ca': slug})
                if original:
                    st.page_link(tool_pages['fusion'], label='Phân tích bản gốc', icon=':material/arrow_forward:',
                                 icon_position='right', query_params={'ca': slug, 'ban': 'goc'})
                else:
                    st.caption('Máy chỉ có bản đã sửa. Bộ dò vẫn chấm được ảnh này.')
    filmstrip(slug)


def analyze(name, raw):
    # Keep the grid mounted across detector updates so the sweep never restarts.
    with scan_slot.container(key='scan', gap=None):
        st.html(f'<div class="scan-face" aria-hidden="true" style="--scan-time:{SCAN_SECONDS}s">'
                '<div class="scan-dots"></div><span class="scan-percent"></span></div>')
        status = st.empty()

    def update(phase):
        percent, label = SCAN_STEPS[phase]
        status.html(f'<style>.scan-percent {{ --scan-complete: {percent}; }}</style>'
                    f'<div class="scan-status" role="status" data-phase="{phase}">{label}</div>')

    try:
        update('prepare')
        started = monotonic()
        ai = get_ai()
        result = inspect_image(raw, ai, update)
        record = Inspection(name, *result, ai.pixel_threshold if ai is not None else None)
        update('ready')
        # Run the sweep alongside inference. On a long scan, only finish the counter.
        sleep(max(0.34, SCAN_SECONDS - (monotonic() - started)))
        return record
    finally:
        scan_slot.empty()


def forget_upload():
    st.session_state.pop('personal_record', None)


def upload():
    with st.container(key='upload'):
        st.html('<h1>Kiểm tra ảnh của bạn</h1><p class="prompt">Kéo thả một ảnh JPEG hoặc PNG vào khung bên dưới, hoặc chọn tệp từ máy.</p>')
        file = st.file_uploader('Chọn ảnh JPEG hoặc PNG', type=['jpg', 'jpeg', 'png'], label_visibility='collapsed',
                                on_change=forget_upload, key='evidence_file')
        st.caption(f'Ảnh một khung hình, tối đa {MAX_UPLOAD_BYTES // 2**20} MiB, {MAX_DEMO_PIXELS:,} pixel, '
                   f'cạnh dài nhất {MAX_DEMO_SIDE} px. Ảnh được chấm ở kích thước gốc và không lưu vào ổ đĩa.')
        if file is not None:
            if st.button('Phân tích ảnh', icon=':material/center_focus_strong:', type='primary'):
                try:
                    record = analyze(file.name, file.getvalue())
                except (ValueError, OSError, Image.DecompressionBombError) as exc:
                    st.error(str(exc))
                else:
                    token = uuid4().hex
                    st.session_state.personal_record = token, record
                    st.switch_page(tool_pages['fusion'], query_params={'anh': token})
        elif 'personal_record' in st.session_state:
            token, record = st.session_state.personal_record
            st.html(f'<p class="filename">Ảnh trong phiên này: <b>{escape(record.name)}</b></p>')
            with st.container(horizontal=True, vertical_alignment='center'):
                st.page_link(tool_pages['fusion'], label='Mở lại kết quả', icon=':material/history:', query_params={'anh': token})
                st.button('Xóa khỏi phiên', icon=':material/delete:', on_click=forget_upload)


def result(tool):
    slug = st.query_params.get('ca')
    token = st.query_params.get('anh')
    original = st.query_params.get('ban') == 'goc'
    if token:
        stored = st.session_state.get('personal_record')
        if not stored or token != stored[0]:
            st.info('Ảnh không còn trong phiên này. Hãy chọn lại tệp để phân tích.')
            st.page_link(upload_page, label='Chọn ảnh', icon=':material/upload:')
            return
        record = stored[1]
        params = {'anh': token}
        back, title = upload_page, 'Ảnh của bạn'
    elif slug in demo_pages and DEMOS[slug].available(original):
        demo = DEMOS[slug]
        back, title = demo_pages[slug], demo.title
        params = {'ca': slug, **({'ban': 'goc'} if original else {})}
        stored = st.session_state.get('demo_record')
        if not stored or stored[0] != params:
            try:
                record = analyze(*demo.read(original))
            except (ValueError, OSError, Image.DecompressionBombError) as exc:
                st.error(str(exc))
                st.page_link(back, label=title, icon=':material/arrow_back:')
                return
            st.session_state.demo_record = params, record
        else:
            record = stored[1]
    else:
        st.info('Không tìm thấy tình huống này trên máy.')
        st.page_link(home, label='Chọn tình huống khác', icon=':material/arrow_back:')
        return
    height, width = record.image.rgb.shape[:2]
    variant = '' if token else ('Bản gốc · ' if original else 'Bản đã sửa · ')
    with st.container(horizontal=True, vertical_alignment='center', key='context'):
        st.page_link(back, label=title, icon=':material/arrow_back:')
        st.html(f'<span class="filename">{variant}{escape(record.name)} · {width} × {height} px</span>')
        if not token and len(demo_pages) > 1:
            tour = ['bai-xe', *(key for key in demo_pages if key != 'bai-xe')]
            following = tour[(tour.index(slug) + 1) % len(tour)]
            st.page_link(demo_pages[following], label=f'Tiếp: {DEMOS[following].title}',
                         icon=':material/arrow_forward:', icon_position='right')
    with st.container(horizontal=True, gap='xsmall', key='tools'):
        for key, page in tool_pages.items():
            title, icon = TOOLS[key]
            st.page_link(page, label=title, icon=f':material/{icon}:', disabled=key == tool, query_params=params)
    show_evidence(record, tool)


demo_pages = {slug: st.Page(lambda slug=slug: preview(slug), title=demo.title, url_path=slug)
              for slug, demo in DEMOS.items() if demo.available()}
home = next(iter(demo_pages.values()))
upload_page = st.Page(upload, title='Ảnh của bạn', url_path='kiem-tra')
tool_pages = {key: st.Page(lambda key=key: result(key), title=title, url_path=key)
              for key, (title, _) in TOOLS.items()}
current = st.navigation([*demo_pages.values(), upload_page, *tool_pages.values()], position='hidden')
st.html(HERE / 'font.css')
st.html(HERE / 'style.css')
active_demo = next((slug for slug, page in demo_pages.items() if page.url_path == current.url_path), None)
header(current.url_path == upload_page.url_path or 'anh' in st.query_params, active_demo or st.query_params.get('ca'))
scan_slot = st.empty()
current.run()
