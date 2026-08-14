"""여러 URL을 한 번에 QR 코드로 생성하는 Streamlit 앱."""

from __future__ import annotations

import streamlit as st
from PIL import Image

from qr_generator import (
    DEFAULT_LOGO_RATIO,
    filename_for,
    image_to_png_bytes,
    images_to_zip,
    make_qr,
    parse_urls,
)

st.set_page_config(page_title="QR Creator", page_icon="▣", layout="wide")

st.title("QR Creator")
st.caption("여러 URL을 한 번에 QR 코드로 만들고, 가운데에 로고 이미지를 넣을 수 있습니다.")

with st.sidebar:
    st.header("옵션")
    box_size = st.slider("QR 크기", min_value=6, max_value=20, value=12, help="값이 클수록 이미지가 커집니다.")
    border = st.slider("여백", min_value=2, max_value=8, value=4)
    logo_ratio = st.slider(
        "로고 비율",
        min_value=0.10,
        max_value=0.25,
        value=DEFAULT_LOGO_RATIO,
        step=0.01,
        help="QR 한 변 대비 로고 크기. 스캔 안정성을 위해 25%를 넘기지 않습니다.",
    )
    fill_color = st.color_picker("QR 색", "#111111")
    back_color = st.color_picker("배경 색", "#FFFFFF")

url_col, logo_col = st.columns([2, 1], gap="large")

with url_col:
    st.subheader("URL")
    url_text = st.text_area(
        "한 줄에 URL 하나씩 입력하세요.",
        height=220,
        placeholder="https://example.com\nhttps://docs.streamlit.io",
        label_visibility="collapsed",
    )
    url_file = st.file_uploader("또는 TXT/CSV 업로드 (한 줄에 URL 하나)", type=["txt", "csv"])

with logo_col:
    st.subheader("가운데 로고")
    logo_file = st.file_uploader("PNG, JPG, WEBP", type=["png", "jpg", "jpeg", "webp"])
    logo_image: Image.Image | None = None
    if logo_file is not None:
        logo_image = Image.open(logo_file)
        st.image(logo_image, caption="업로드한 로고", width=160)
    else:
        st.info("로고가 없어도 QR은 생성됩니다.")

if url_file is not None:
    extra = url_file.getvalue().decode("utf-8", errors="ignore")
    url_text = f"{url_text}\n{extra}" if url_text else extra

urls = parse_urls(url_text or "")
generate = st.button("QR 생성", type="primary", disabled=not urls)

if not urls:
    st.warning("URL을 한 줄에 하나씩 입력하세요.")
    st.stop()

st.write(f"입력된 URL **{len(urls)}**개")

if generate or "qr_items" in st.session_state:
    if generate:
        items: list[tuple[str, str, Image.Image]] = []
        progress = st.progress(0, text="QR 생성 중...")
        for i, url in enumerate(urls, start=1):
            image = make_qr(
                url,
                logo_image,
                box_size=box_size,
                border=border,
                logo_ratio=logo_ratio,
                fill_color=fill_color,
                back_color=back_color,
            )
            items.append((filename_for(i, url), url, image))
            progress.progress(i / len(urls), text=f"QR 생성 중... {i}/{len(urls)}")
        progress.empty()
        st.session_state.qr_items = items

    items = st.session_state.qr_items
    zip_bytes = images_to_zip([(name, image) for name, _, image in items])
    st.download_button(
        "전체 ZIP 다운로드",
        data=zip_bytes,
        file_name="qr_codes.zip",
        mime="application/zip",
        type="primary",
    )

    st.subheader("미리보기")
    columns = st.columns(4)
    for i, (name, url, image) in enumerate(items):
        with columns[i % 4]:
            st.image(image, caption=url, use_container_width=True)
            st.download_button(
                "PNG",
                data=image_to_png_bytes(image),
                file_name=name,
                mime="image/png",
                key=f"dl-{i}",
            )
