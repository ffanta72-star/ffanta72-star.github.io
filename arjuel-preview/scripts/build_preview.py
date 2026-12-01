#!/usr/bin/env python3
"""Build the static ARJUEL preview from live-site extracts and config/site.json."""

import html
import json
import re
import shutil
import subprocess
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIG = json.loads((ROOT / "config" / "site.json").read_text(encoding="utf-8"))
HOME_HTML = Path("/tmp/arjuel/home.html")
PDP_DIR = Path("/tmp/arjuel/pdp")
IMG_ROOT = ROOT / "assets" / "img"
UA = "Mozilla/5.0 (compatible; ARJUELPreview/1.0)"

BAGS = [
    {"no": 59, "slug": "pouch-white", "kind": "pouch", "kind_label": "파우치", "color": "화이트", "group": "파우치"},
    {"no": 60, "slug": "pouch-black", "kind": "pouch", "kind_label": "파우치", "color": "블랙", "group": "파우치"},
    {"no": 61, "slug": "mini-white", "kind": "mini", "kind_label": "미니백", "color": "화이트", "group": "미니백"},
    {"no": 62, "slug": "mini-black", "kind": "mini", "kind_label": "미니백", "color": "블랙", "group": "미니백"},
    {"no": 63, "slug": "bag-s-white", "kind": "s", "kind_label": "가방", "color": "화이트", "group": "가방 S"},
    {"no": 64, "slug": "bag-s-black", "kind": "s", "kind_label": "가방", "color": "블랙", "group": "가방 S"},
    {"no": 65, "slug": "bag-m-white", "kind": "m", "kind_label": "가방", "color": "화이트", "group": "가방 M"},
    {"no": 66, "slug": "bag-m-black", "kind": "m", "kind_label": "가방", "color": "블랙", "group": "가방 M"},
    {"no": 67, "slug": "bag-l-white", "kind": "l", "kind_label": "가방", "color": "화이트", "group": "가방 L"},
    {"no": 68, "slug": "bag-l-black", "kind": "l", "kind_label": "가방", "color": "블랙", "group": "가방 L"},
]

PAY_LINES = [
    "고액결제의 경우 안전을 위해 카드사에서 확인전화를 드릴 수도 있습니다. 확인과정에서 도난 카드의 사용이나 타인 명의의 주문등",
    "정상적인 주문이 아니라고 판단될 경우 임의로 주문을 보류 또는 취소할 수 있습니다.",
    "무통장 입금은 상품 구매 대금은 PC뱅킹, 인터넷뱅킹, 텔레뱅킹 혹은 가까운 은행에서 직접 입금하시면 됩니다.",
    "주문시 입력한 입금자명과 실제입금자의 성명이 반드시 일치하여야 하며, 7일 이내로 입금을 하셔야 하며 입금되지",
    "않은 주문은 자동취소 됩니다.",
]

RETURN_INTRO = [
    "※ 아트웍 작품은 교환 또는 반품이 불가능 합니다.",
    "※ 아래 조건은 공산품 관련 내용입니다.",
]
RETURN_CAN = [
    "아트웍 작품은 교환 및 반품이 불가능 합니다.",
    "교환 및 반품은 카카오톡을 통해 판매자로 하여금 사전 동의를 얻은 경우에 가능합니다.",
    "계약내용에 관한 서면을 받은 날부터 7일. 단, 그 서면을 받은 때보다 재화등의 공급이 늦게 이루어진 경우에는 재화등을 공급받거나 재화등의 공급이 시작된 날부터 7일 이내",
    "공급받으신 상품 및 용역의 내용이 표시.광고 내용과 다르거나 계약내용과 다르게 이행된 때에는 당해 재화 등을 공급받은 날 부터 3개월이내, 그사실을 알게 된 날 또는 알 수 있었던 날부터 30일이내",
]
RETURN_CANNOT = [
    "아트웍 작품은 교환 및 반품이 불가능 합니다.",
    "아트웍을 포함한 공산품의 경우 배송 당시와 동일하게 제품 및 패키지를 포함하지 않은경우",
    "교환 및 반품이 카카오톡을 통한 사전 동의 없이 진행된 경우 통보 없이 반송될 수 있습니다.",
    "이용자에게 책임 있는 사유로 재화 등이 멸실 또는 훼손된 경우(다만, 재화 등의 내용을 확인하기 위하여 포장 등을 훼손한 경우에는 청약철회를 할 수 있습니다)",
    "이용자의 사용 또는 일부 소비에 의하여 재화 등의 가치가 현저히 감소한 경우",
    "시간의 경과에 의하여 재판매가 곤란할 정도로 재화등의 가치가 현저히 감소한 경우",
    "복제가 가능한 재화등의 포장을 훼손한 경우",
    "개별 주문 생산되는 재화 등 청약철회시 판매자에게 회복할 수 없는 피해가 예상되어 소비자의 사전 동의를 얻은 경우",
    "디지털 콘텐츠의 제공이 개시된 경우, (다만, 가분적 용역 또는 가분적 디지털콘텐츠로 구성된 계약의 경우 제공이 개시되지 아니한 부분은 청약철회를 할 수 있습니다.)",
]
AS_LINES = [
    "아트웍 작품은 AS가 불가능 합니다.",
    "제품 구매 영수증 또는 보증서를 지참해야 수리가 가능해요. (온라인 구매시 구매내역)",
    "품질보증 기간 제품 수령일 기준 3개월 이내에 상품의 불량이 확인된 경우 무상 수선이 진행됩니다.",
    "사용에 의한 소재 및 장식 손상의 경우 품질보증기간에 관계없이 유상 수선이 진행됩니다.",
    "공정거래위원회가 권고하는 「소비자분쟁해결 기준」에 따라 결함이 있는 제품의 보상 우선순위는 무상 수선이 우선시 됩니다.",
    "수선 불가 판정 시 폐기 처분 가능성도 있으니, 미리 문의하여 확인하는 것이 좋습니다.",
    "수선이 불가능할 경우 또는 교환이 불가능할 시에만 환불이 가능합니다.",
]
AS_TAIL = [
    "※ 고객님의 마음이 바뀌어 교환, 반품을 하실 경우 상품반송 비용은 고객님께서 부담하셔야 합니다.",
    "(색상 교환, 사이즈 교환 등 포함)",
]
SHIP_TAIL = [
    "배송 안내 : 산간벽지나 도서지방은 별도의 추가금액을 지불하셔야 하는 경우가 있습니다.",
    "고객님께서 주문하신 상품은 입금 확인후 배송해 드립니다. 다만, 상품종류에 따라서 상품의 배송이 다소 지연될 수 있습니다.",
]


def esc(value):
    return html.escape(str(value), quote=True)


def fetch(url, dest: Path):
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.stat().st_size > 0:
        return dest
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Referer": "https://arjuel.com/"})
    try:
        with urllib.request.urlopen(req, timeout=40) as res:
            dest.write_bytes(res.read())
    except Exception as exc:
        print("FAIL", url, exc)
        if dest.exists():
            dest.unlink()
        return None
    return dest


def field(block, title):
    match = re.search(
        rf'data-title="{title}"[\s\S]*?</strong>\s*<span[^>]*>(.*?)</span>',
        block,
    )
    if not match:
        return ""
    text = html.unescape(re.sub(r"<[^>]+>", "", match.group(1)))
    return re.sub(r"\s+", " ", text).strip()


def parse_cards(path):
    raw = path.read_text(encoding="utf-8", errors="replace")
    parts = re.split(r'<li[^>]*class="[^"]*item[^"]*"', raw)
    items = []
    seen = set()
    for part in parts[1:]:
        href = re.search(r'href="(/product/[^"]+)"', part)
        alt = re.search(r'alt="([^"]+)"', part)
        img = re.search(r'src="(//ecimg[^"]+)"', part)
        if not alt or not href:
            continue
        number = re.search(r"/(\d+)/", href.group(1))
        key = int(number.group(1)) if number else href.group(1)
        if key in seen:
            continue
        seen.add(key)
        items.append(
            {
                "name": html.unescape(alt.group(1)).strip(),
                "href": href.group(1),
                "no": int(number.group(1)) if number else None,
                "img": "https:" + img.group(1) if img else "",
                "summary": field(part, "summary_desc"),
                "simple": field(part, "simple_desc"),
                "price": field(part, "product_price"),
                "custom": field(part, "product_custom"),
            }
        )
    return items


def detail_images(product_no):
    raw = (PDP_DIR / f"p{product_no}.html").read_text(encoding="utf-8", errors="replace")
    start = raw.find('id="prdDetail"')
    end = raw.find('id="prdReview"', start)
    chunk = raw[start:end]
    urls = []
    for src in re.findall(r'(?:ec-data-src|src)="(//[^"]+\.(?:jpg|jpeg|png|webp))"', chunk, re.I):
        full = "https:" + src
        if full not in urls:
            urls.append(full)
    big = []
    for src in re.findall(r'(?:ec-data-src|src)="(//ecimg[^"]+/web/product/big/[^"]+)"', raw):
        full = "https:" + src
        if full not in big:
            big.append(full)
    return big, urls


def rel(depth, path):
    prefix = "../" * depth
    return prefix + path


def head(title, depth):
    css = rel(depth, "assets/css/site.css")
    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex,nofollow">
<title>{esc(title)}</title>
<link rel="stylesheet" href="{css}">
</head>
<body>
<div class="preview-banner">미리보기 시안 · 실제 주문 불가</div>
"""


def header(depth, current):
    js = rel(depth, "assets/js/preview.js")
    home = rel(depth, "index.html")
    links = [
        ("bags.html", "아트백", False),
        ("brand.html", "브랜드", False),
        ("handcream.html", "핸드크림", True),
        ("artworks.html", "원화", True),
    ]
    nav = []
    for href, label, sub in links:
        cls = ' class="sub"' if sub else ""
        aria = ' aria-current="page"' if href == current else ""
        nav.append(f'<a href="{rel(depth, href)}"{cls}{aria}>{label}</a>')
    return f"""<header class="header">
  <div class="header-inner">
    <a class="logo" href="{home}">ARJUEL<small>CHUNGDAM</small></a>
    <button class="nav-toggle" type="button" data-nav-toggle aria-expanded="false" aria-controls="site-nav">메뉴</button>
    <nav class="nav" id="site-nav" data-nav>
      {''.join(nav)}
    </nav>
  </div>
</header>
"""


def footer(depth):
    c = CONFIG
    tel = c["전화"].replace("-", "")
    return f"""<footer class="footer" id="footer">
  <div class="footer-inner">
    <div class="cols">
      <div>
        <h2>고객센터</h2>
        <p><a href="tel:{tel}">{esc(c["전화"])}</a></p>
        <p>카카오톡 채널 <a href="{esc(c["카카오톡링크"])}" rel="noopener noreferrer">{esc(c["카카오톡채널"])}</a></p>
        <p>{esc(c["CS운영시간"]).replace(", 주말", ",<br>주말")}</p>
        <p>이메일 <a href="mailto:{esc(c["이메일"])}">{esc(c["이메일"])}</a></p>
      </div>
      <div>
        <h2>판매자 정보</h2>
        <dl>
          <dt>상호</dt><dd>{esc(c["상호"])}</dd>
          <dt>대표자</dt><dd>{esc(c["대표자"])}</dd>
          <dt>사업자등록번호</dt><dd>{esc(c["사업자등록번호"])}</dd>
          <dt>통신판매업신고</dt><dd>{esc(c["통신판매업신고"])}</dd>
          <dt>사업장주소</dt><dd>{esc(c["사업장주소"])}</dd>
          <dt>개인정보보호책임자</dt><dd>{esc(c["개인정보보호책임자"])}</dd>
          <dt>호스팅제공</dt><dd>{esc(c["호스팅제공"])}</dd>
        </dl>
      </div>
      <div>
        <h2>교환·반품 주소</h2>
        <p>{esc(c["반품주소"])}</p>
        <p class="fine">우편번호는 확인되지 않아 적지 않았습니다. 사업장주소와 반품주소는 다릅니다.</p>
      </div>
    </div>
    <p class="fine">이 사이트는 아르주엘 리뉴얼 미리보기 시안입니다. 주문, 결제, 문의 접수를 받지 않습니다. 검색엔진 수집을 거부합니다.</p>
  </div>
</footer>
<script src="{rel(depth, "assets/js/preview.js")}"></script>
</body>
</html>
"""


def page(title, depth, current, body):
    return head(title, depth) + header(depth, current) + body + footer(depth)


def ul(items):
    return "<ul>" + "".join(f"<li>{esc(item)}</li>" for item in items) + "</ul>"


def money_label(price, custom):
    price = price.replace("판매가", "").strip()
    custom = custom.replace("소비자가", "").strip()
    bits = []
    if custom and custom != price and custom.rstrip("원") not in price:
        bits.append(f'<span class="strike">소비자가 {esc(custom)}</span>')
    bits.append(esc(price))
    return " ".join(bits)


def shipping_for(bag):
    if bag["no"] <= 62:
        return {"region": "전국지역", "fee": "3,500원", "period": "1일 ~ 3일"}
    return {"region": "전국", "fee": "무료", "period": "2일 ~ 5일"}


def policy_html(bag):
    ship = shipping_for(bag)
    address = CONFIG["반품주소"]
    parts = [
        "<section class='policy'>",
        "<h2>배송정보</h2>",
        "<ul>",
        "<li>배송 방법 : 택배</li>",
        f"<li>배송 지역 : {esc(ship['region'])}</li>",
        f"<li>배송 비용 : {esc(ship['fee'])}</li>",
        f"<li>배송 기간 : {esc(ship['period'])}</li>",
    ]
    for line in SHIP_TAIL:
        parts.append(f"<li>{esc(line)}</li>")
    parts.append("</ul>")
    parts.append("<h2>상품결제정보</h2>")
    parts.append("".join(f"<p>{esc(line)}</p>" for line in PAY_LINES))
    parts.append("<h2>교환 및 반품정보</h2>")
    for line in RETURN_INTRO:
        parts.append(f"<p>{esc(line)}</p>")
    parts.append("<p>교환 및 반품 주소</p>")
    parts.append(f"<ul><li>{esc(address)}</li></ul>")
    parts.append("<p>교환 및 반품이 가능한 경우</p>")
    parts.append(ul(RETURN_CAN))
    parts.append("<p>교환 및 반품이 불가능한 경우</p>")
    parts.append(ul(RETURN_CANNOT))
    parts.append("<h2>가방 AS 정책</h2>")
    parts.append(ul(AS_LINES))
    for line in AS_TAIL:
        parts.append(f"<p>{esc(line)}</p>")
    parts.append("</section>")
    return "\n".join(parts)


def disclosure_html(bag):
    phone = CONFIG["전화"]
    rows = [
        ("종류", bag["kind_label"]),
        ("색상", bag["color"]),
        ("부위별 소재", "미정(추후 기재)"),
        ("크기", "미정(추후 기재)"),
        ("제조자", "미정(추후 기재)"),
        ("제조국", "한국"),
        ("취급 시 주의사항", "미정(추후 기재)"),
        ("품질보증기준", ul(AS_LINES)),
        ("A/S 책임자와 전화번호", f"책임자 미정(추후 기재) / {esc(phone)}"),
    ]
    body = []
    for key, value in rows:
        cell = value if key in ("품질보증기준", "A/S 책임자와 전화번호") else esc(value)
        if key == "A/S 책임자와 전화번호":
            cell = value
        body.append(f"<tr><th scope='row'>{esc(key)}</th><td>{cell}</td></tr>")
    return (
        "<section><h2>상품정보제공고시</h2>"
        "<p class='note'>부위별 소재, 크기, 제조자, 취급 시 주의사항, A/S 책임자는 확인 전이라 추측해 적지 않았습니다.</p>"
        f"<table class='spec'><tbody>{''.join(body)}</tbody></table></section>"
    )


def write(path: Path, text: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def build_catalog():
    cards = parse_cards(HOME_HTML)
    cream = [c for c in cards if "핸드크림" in c["name"]]
    art = [c for c in cards if c not in cream and c["no"] and c["no"] < 59]
    jobs = []
    share_dest = IMG_ROOT / "share.jpg"
    if not share_dest.exists():
        png = Path("/tmp/arjuel/img/share.png")
        if not png.exists():
            fetch(
                "https://ecimg.cafe24img.com/pg1596b63650757037/arjuel/web/upload/share-image-1-a863e4b431c89da119b9ae225241a8c3.png",
                png,
            )
        subprocess.check_call(
            ["ffmpeg", "-y", "-i", str(png), "-frames:v", "1", "-update", "1", "-q:v", "4", str(share_dest)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

    bag_records = []
    for bag in BAGS:
        raw = (PDP_DIR / f"p{bag['no']}.html").read_text(encoding="utf-8", errors="replace")
        title = re.search(r"<title>(.*?)</title>", raw, re.S).group(1).strip()
        price_match = re.search(r"판매가</span></th>\s*<td>(.*?)</td>", raw, re.S)
        price = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", price_match.group(1)))).strip()
        bigs, details = detail_images(bag["no"])
        card = next(c for c in parse_bag_cards() if c["no"] == bag["no"])
        record = {**bag, "name": title, "price": price, "card": "", "hero": "", "details": []}
        folder = IMG_ROOT / "bags" / bag["slug"]
        jobs.append((card["img"], folder / "card.jpg", record, "card"))
        if bigs:
            jobs.append((bigs[0], folder / "hero.jpg", record, "hero"))
        for index, url in enumerate(details, start=1):
            jobs.append((url, folder / f"detail-{index:02d}.jpg", record, f"d{index}"))
        bag_records.append(record)

    cream_out = []
    for item in cream:
        dest = IMG_ROOT / "cream" / f"{item['no']}.jpg"
        jobs.append((item["img"], dest, item, "img"))
        cream_out.append(item)
    art_out = []
    for item in art:
        dest = IMG_ROOT / "art" / f"{item['no']}.jpg"
        jobs.append((item["img"], dest, item, "img"))
        art_out.append(item)

    def run(job):
        url, dest, obj, key = job
        saved = fetch(url, dest)
        return obj, key, saved, dest

    with ThreadPoolExecutor(max_workers=8) as pool:
        futures = [pool.submit(run, job) for job in jobs]
        for future in as_completed(futures):
            obj, key, saved, dest = future.result()
            web = dest.relative_to(ROOT).as_posix()
            if key == "card":
                obj["card"] = web
            elif key == "hero":
                obj["hero"] = web if saved else ""
            elif key.startswith("d"):
                if saved:
                    obj["details"].append(web)
            elif key == "img":
                obj["file"] = web if saved else ""

    for record in bag_records:
        record["details"] = sorted(record["details"])
        if not record["hero"]:
            record["hero"] = record["card"]
    return bag_records, cream_out, art_out


def parse_bag_cards():
    raw = Path("/tmp/arjuel/bags.html").read_text(encoding="utf-8", errors="replace")
    parts = re.split(r'<li[^>]*class="[^"]*item[^"]*"', raw)
    items = []
    seen = set()
    for part in parts[1:]:
        href = re.search(r'href="(/product/[^"]+)"', part)
        img = re.search(r'src="(//ecimg[^"]+)"', part)
        if not href or not img:
            continue
        number = int(re.search(r"/(\d+)/", href.group(1)).group(1))
        if number in seen:
            continue
        seen.add(number)
        items.append({"no": number, "img": "https:" + img.group(1)})
    return items


def render(bags, cream, art):
    by_slug = {b["slug"]: b for b in bags}

    def img_from(record, depth):
        path = record["hero"] or record["card"]
        return rel(depth, path)

    hero = by_slug["bag-s-white"]
    mini = by_slug["mini-white"]
    index = f"""
<main>
  <section class="hero">
    <div class="hero-copy">
      <p class="kicker">ARJUEL ART BAG</p>
      <h1>아르주엘 아트백, 공식 몰에서 만납니다.</h1>
      <p class="lead">가방 열 가지를 앞에 둔 공식 온라인 미리보기입니다. 주문과 결제는 열리지 않습니다.</p>
      <div class="actions">
        <a class="btn" href="bags.html">아트백 보러가기</a>
        <a class="btn-line" href="brand.html">브랜드 · 5311</a>
      </div>
    </div>
    <div class="hero-photo">
      <img src="{esc(hero['hero'])}" alt="{esc(hero['name'])}">
    </div>
  </section>
  <div class="wrap">
    <section class="section">
      <p class="kicker">Lineup</p>
      <h2>라인업</h2>
      <p class="note">가격은 arjuel.com 상품 페이지의 판매가입니다. 재고 수량은 그 페이지에 표시되어 있지 않습니다.</p>
      <div class="lineup">
        {lineup_cards(bags)}
      </div>
    </section>
    <section class="section">
      <p class="kicker">5311</p>
      <h2>작가와 원목 캔버스</h2>
      <div class="split">
        <img src="assets/img/share.jpg" alt="Art in the Ordinary. arjuel.com에 게시된 공유 이미지">
        <div class="quote">
          <p>원화 상품 요약에는 작가명 5311, 연도, 호수, 크기가 적혀 있습니다.</p>
          <p>가방 상세 이미지에는 원목 캔버스 패키지를 걸어 두는 안내가 있습니다. 작품별 수량과 번호는 이 시안에 적지 않습니다.</p>
          <div class="actions">
            <a class="btn-line" href="brand.html">브랜드 소개</a>
            <a class="btn-line" href="artworks.html">원화 보기</a>
          </div>
        </div>
      </div>
    </section>
    <section class="section">
      <p class="kicker">Wear</p>
      <h2>사진에 보이는 끈</h2>
      <div class="split">
        <figure>
          <img src="{esc(hero['hero'])}" alt="{esc(hero['name'])} 상품 사진">
          <figcaption class="note">가방 S 상세 사진에는 손잡이와 어깨 끈이 함께 있습니다.</figcaption>
        </figure>
        <figure>
          <img src="{esc(mini['hero'])}" alt="{esc(mini['name'])} 상품 사진">
          <figcaption class="note">미니백 상품 사진에는 금속 체인과 고리가 보입니다.</figcaption>
        </figure>
      </div>
    </section>
    <section class="section">
      <p class="kicker">Also</p>
      <h2>핸드크림과 원화</h2>
      <p class="note">보조 메뉴입니다. 원화는 문의 안내만 두고, 이 시안에서는 문의도 받지 않습니다.</p>
      <div class="cards cols-3">
        {teaser_cream(cream[:3])}
        <article class="card"><a class="hit" href="artworks.html"><div class="thumb"><img src="{esc(art[0]['file'])}" alt=""></div><div class="body"><h3>원화</h3><p class="meta">5311 · 개별 문의</p></div></a></article>
      </div>
    </section>
    <section class="section">
      <p class="kicker">Guide</p>
      <h2>구매 안내</h2>
      <div class="cards cols-3">
        <article class="panel"><h3>배송</h3><p>파우치·미니백은 택배, 배송 지역 전국지역, 배송비 3,500원, 기간 1일 ~ 3일입니다. 가방 S·M·L은 택배, 배송 지역 전국, 배송비 무료, 기간 2일 ~ 5일입니다.</p></article>
        <article class="panel"><h3>상담</h3><p>전화 {esc(CONFIG['전화'])}<br>카카오톡 채널 {esc(CONFIG['카카오톡채널'])}<br>{esc(CONFIG['CS운영시간'])}</p></article>
        <article class="panel"><h3>교환·반품</h3><p>주소는 {esc(CONFIG['반품주소'])}입니다. 그 외 문구는 현재 상품 페이지 문장을 그대로 두었습니다.</p></article>
      </div>
    </section>
  </div>
</main>
"""
    write(ROOT / "index.html", page("아르주엘 아트백 미리보기", 0, "", index))

    groups = []
    order = ["파우치", "미니백", "가방 S", "가방 M", "가방 L"]
    chips = ['<button class="chip is-on" type="button" data-filter="all">전체</button>']
    kind_keys = {"파우치": "pouch", "미니백": "mini", "가방 S": "s", "가방 M": "m", "가방 L": "l"}
    for label in order:
        chips.append(f'<button class="chip" type="button" data-filter="{kind_keys[label]}">{esc(label)}</button>')
    cards_html = []
    for bag in sorted(bags, key=lambda b: (order.index(b["group"]), b["color"] != "화이트")):
        ship = shipping_for(bag)
        cards_html.append(
            f"""<article class="card" data-kind="{bag['kind']}">
              <a class="hit" href="products/{bag['slug']}.html">
                <div class="thumb"><img src="{esc(bag['card'])}" alt="{esc(bag['name'])}"></div>
                <div class="body">
                  <p class="meta">{esc(bag['group'])} · {esc(bag['color'])}</p>
                  <h3>{esc(bag['name'])}</h3>
                  <p class="price">{esc(bag['price'])}</p>
                  <p class="meta">배송비 {esc(ship['fee'])} · {esc(ship['period'])}</p>
                </div>
              </a>
            </article>"""
        )
    bags_page = f"""
<main class="wrap">
  <p class="crumbs">홈 / 아트백</p>
  <h1 class="page-title">아트백</h1>
  <p class="lead">arjuel.com Bag Collection의 가방 10개입니다. 이름은 상품 페이지 제목을 그대로 썼습니다.</p>
  <div class="filters">{''.join(chips)}</div>
  <div class="cards cols-4">{''.join(cards_html)}</div>
</main>
"""
    write(ROOT / "bags.html", page("아트백 — 아르주엘 미리보기", 0, "bags.html", bags_page))

    for bag in bags:
        ship = shipping_for(bag)
        shots = [bag["hero"]] + [d for d in bag["details"] if d != bag["hero"]]
        thumbs = []
        for index, src in enumerate(shots):
            on = " is-on" if index == 0 else ""
            thumbs.append(
                f'<button type="button" class="{on.strip()}" data-shot="{rel(1, src)}" data-alt="{esc(bag["name"])} 사진 {index+1}"><img src="{rel(1, src)}" alt=""></button>'
            )
        inquiry = "개별 문의" if "개별문의" in bag["price"] else "바로 구매"
        body = f"""
<main class="wrap">
  <p class="crumbs"><a href="../index.html">홈</a> / <a href="../bags.html">아트백</a> / {esc(bag['name'])}</p>
  <div class="pdp">
    <div>
      <div class="gallery-main"><img data-gallery-main src="{rel(1, bag['hero'])}" alt="{esc(bag['name'])}"></div>
      <div class="thumbs">{''.join(thumbs)}</div>
    </div>
    <div class="buybox">
      <p class="kicker">{esc(bag['group'])}</p>
      <h1>{esc(bag['name'])}</h1>
      <p class="price">{esc(bag['price'])}</p>
      <p class="meta">색상 {esc(bag['color'])}</p>
      <p class="meta">배송 방법 : 택배<br>배송 지역 : {esc(ship['region'])}<br>배송 비용 : {esc(ship['fee'])}<br>배송 기간 : {esc(ship['period'])}</p>
      <p class="note">재고 수량은 현재 상품 페이지에 표시되어 있지 않습니다.</p>
      <div class="buy-row">
        <button class="btn" type="button" data-preview>{inquiry}</button>
        <a class="btn-line" href="{esc(CONFIG['카카오톡링크'])}" rel="noopener noreferrer">카카오톡 문의</a>
      </div>
      <p class="preview-note" id="preview-note" hidden tabindex="-1">미리보기 시안에서는 주문을 받지 않습니다.</p>
      <p class="meta"><a href="https://arjuel.com/product/detail.html?product_no={bag['no']}">현재 arjuel.com 상품 페이지</a></p>
    </div>
  </div>
  <section class="section">
    {disclosure_html(bag)}
  </section>
  <section class="section">
    <h2>상품 상세 이미지</h2>
    <p class="note">아래 이미지는 arjuel.com 상품 상세에 올라온 파일입니다.</p>
    <div class="detail-stack">
      {''.join(f'<img src="{rel(1, src)}" alt="{esc(bag["name"])} 상세 이미지">' for src in bag['details'])}
    </div>
  </section>
  <section class="section">
    {policy_html(bag)}
  </section>
</main>
"""
        write(ROOT / "products" / f"{bag['slug']}.html", page(f"{bag['name']} — 아르주엘 미리보기", 1, "bags.html", body))

    brand = f"""
<main class="wrap">
  <p class="crumbs">홈 / 브랜드</p>
  <p class="kicker">ARJUEL · 5311</p>
  <h1>브랜드와 작가</h1>
  <div class="split">
    <img src="assets/img/share.jpg" alt="Art in the Ordinary. arjuel.com 공유 이미지">
    <div>
      <p>아르주엘 공식 온라인의 상품은 아트백, 핸드크림, 원화로 나뉩니다. 이 시안은 아트백을 앞에 둡니다.</p>
      <p>공유 이미지에는 Art in the Ordinary가 적혀 있습니다. 상품 상세 이미지의 워드마크는 ARJUEL CHUNGDAM입니다.</p>
    </div>
  </div>
  <section class="section">
    <h2>5311</h2>
    <p>원화 상품 요약에는 작가명 5311, 연도, 호수, 크기가 함께 적혀 있습니다. 예를 들어 목록의 요약은 호수와 센티미터 크기를 적습니다.</p>
    <p>작가 약력은 회사소개 페이지와 상품 페이지의 본문 텍스트에서 확인하지 못했습니다. 확인되지 않은 경력은 적지 않습니다.</p>
    <p>가방 상세 이미지에는 원목 캔버스 패키지 안내가 있습니다. 원화 단품과 가방은 목록을 나누어 두었습니다.</p>
    <div class="actions">
      <a class="btn" href="bags.html">아트백</a>
      <a class="btn-line" href="artworks.html">원화</a>
    </div>
  </section>
</main>
"""
    write(ROOT / "brand.html", page("브랜드 · 5311 — 아르주엘 미리보기", 0, "brand.html", brand))

    cream_cards = []
    for item in cream:
        desc = item["simple"] or item["summary"]
        cream_cards.append(
            f"""<article class="card">
              <div class="thumb"><img src="{esc(item.get('file',''))}" alt="{esc(item['name'])}"></div>
              <div class="body">
                <h3>{esc(item['name'])}</h3>
                <p class="meta">{esc(item['summary'])}</p>
                <p>{esc(desc)}</p>
                <p class="price">{money_label(item['price'], item['custom'])}</p>
              </div>
            </article>"""
        )
    cream_page = f"""
<main class="wrap">
  <p class="crumbs">홈 / 핸드크림</p>
  <h1>핸드크림</h1>
  <p class="lead">보조 메뉴입니다. 이름, 설명, 가격은 arjuel.com 목록에 있는 문구입니다. 주문은 받지 않습니다.</p>
  <div class="cards cols-3">{''.join(cream_cards)}</div>
  <p class="note">세트 상품은 목록에 소비자가와 판매가가 함께 있습니다. 차이 이유는 그 목록에 적혀 있지 않아 할인 사유를 만들지 않았습니다.</p>
</main>
"""
    write(ROOT / "handcream.html", page("핸드크림 — 아르주엘 미리보기", 0, "handcream.html", cream_page))

    art_cards = []
    for item in art:
        art_cards.append(
            f"""<article class="card">
              <div class="thumb"><img src="{esc(item.get('file',''))}" alt="{esc(item['name'])}"></div>
              <div class="body">
                <h3>{esc(item['name'])}</h3>
                <p class="meta">{esc(item['summary'])}</p>
                <p class="meta">믹스드미디어 · 합성피혁(인조가죽)</p>
                <p class="price">{esc(item['price'])}</p>
                <button class="btn-line" type="button" data-preview>문의</button>
              </div>
            </article>"""
        )
    art_page = f"""
<main class="wrap">
  <p class="crumbs">홈 / 원화</p>
  <h1>원화</h1>
  <p class="lead">5311 작품입니다. 판매는 개별 문의로만 안내하며, 이 시안에서는 문의와 주문을 받지 않습니다.</p>
  <p class="preview-note" id="preview-note" hidden tabindex="-1">미리보기 시안에서는 문의를 받지 않습니다.</p>
  <div class="cards cols-4">{''.join(art_cards)}</div>
</main>
"""
    write(ROOT / "artworks.html", page("원화 — 아르주엘 미리보기", 0, "artworks.html", art_page))

    (ROOT / "robots.txt").write_text("User-agent: *\nDisallow: /\n", encoding="utf-8")
    catalog = {
        "bags": [
            {
                "no": b["no"],
                "name": b["name"],
                "slug": b["slug"],
                "color": b["color"],
                "price": b["price"],
                "shipping": shipping_for(b),
            }
            for b in bags
        ]
    }
    (ROOT / "data").mkdir(exist_ok=True)
    (ROOT / "data" / "bags.json").write_text(json.dumps(catalog, ensure_ascii=False, indent=2), encoding="utf-8")


def lineup_cards(bags):
    specs = [
        ("pouch", "파우치", "pouch-white"),
        ("mini", "미니백", "mini-white"),
        ("s", "가방 S", "bag-s-white"),
        ("m", "가방 M", "bag-m-white"),
        ("l", "가방 L", "bag-l-white"),
    ]
    by = {b["slug"]: b for b in bags}
    html_cards = []
    for kind, label, slug in specs:
        bag = by[slug]
        ship = shipping_for(bag)
        html_cards.append(
            f"""<article class="card">
              <a class="hit" href="products/{slug}.html">
                <div class="thumb"><img src="{esc(bag['card'])}" alt="{esc(bag['name'])}"></div>
                <div class="body">
                  <h3>{esc(label)}</h3>
                  <p class="price">{esc(bag['price'])}</p>
                  <p class="meta">화이트 · 블랙</p>
                  <p class="meta">배송비 {esc(ship['fee'])} · {esc(ship['period'])}</p>
                </div>
              </a>
            </article>"""
        )
    return "".join(html_cards)


def teaser_cream(items):
    bits = []
    for item in items:
        bits.append(
            f"""<article class="card"><a class="hit" href="handcream.html"><div class="thumb"><img src="{esc(item.get('file',''))}" alt="{esc(item['name'])}"></div><div class="body"><h3>{esc(item['name'])}</h3><p class="price">{money_label(item['price'], item['custom'])}</p></div></a></article>"""
        )
    return "".join(bits)


def main():
    if not HOME_HTML.exists():
        raise SystemExit("missing /tmp/arjuel/home.html")
    bags, cream, art = build_catalog()
    render(bags, cream, art)
    print(f"bags {len(bags)} cream {len(cream)} art {len(art)}")
    missing = [b["slug"] for b in bags if not b["details"]]
    print("missing details", missing)


if __name__ == "__main__":
    main()
