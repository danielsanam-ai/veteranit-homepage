"""영어판 en/index.html 을 한국어 index.html 에서 만든다.

    python tools/build_en.py

한국어 페이지를 고친 뒤 실행하고 en/index.html 도 함께 커밋한다.
번역이 없는 한국어 문장이 남으면 줄 번호를 보여 주고 실패한다 → 아래 T 에 (한국어, 영어) 를 더한다.
번역은 긴 문장부터 바꾼다 (짧은 낱말이 긴 문장 일부를 먼저 바꾸지 않게).
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / 'index.html'
OUT = ROOT / 'en' / 'index.html'

# 영어판에만 있는 한국어 (언어 버튼)
ALLOWED_HANGUL = ['한국어']

# ── 번역이 아닌 고정 바꿈: (찾을 것, 바꿀 것). 반드시 있어야 한다 ──
FIXED = [
    ('<html lang="ko">', '<html lang="en">'),
    ('<link rel="canonical" href="https://veteranit.co.kr/">', '<link rel="canonical" href="https://veteranit.co.kr/en/">'),
    ('<meta property="og:url" content="https://veteranit.co.kr/">', '<meta property="og:url" content="https://veteranit.co.kr/en/">'),
    ('<meta property="og:locale" content="ko_KR">', '<meta property="og:locale" content="en_US">\n<meta property="og:locale:alternate" content="ko_KR">'),
    ('href="./', 'href="../'),
    ('src="./', 'src="../'),
    ('<a href="/en/" class="nav-lang" data-lang="en" hreflang="en" lang="en" aria-label="English">EN</a>',
     '<a href="/?lang=ko" class="nav-lang" data-lang="ko" hreflang="ko" lang="ko" aria-label="Korean">한국어</a>'),
    # TapeVault 공식 사이트는 영어 화면으로 (tapevault.net 은 ?lang=en 으로 언어를 고정)
    ('href="https://tapevault.net/"', 'href="https://tapevault.net/?lang=en"'),
    # 영어판에만: TapeVault 해외 구매 안내
    ('공식 홈페이지 →</a>\n  </div>\n',
     '공식 홈페이지 →</a>\n  </div>\n'
     '  <div class="tv-global">\n'
     '    <div>\n'
     '      <div class="tv-global-t">// AVAILABLE WORLDWIDE</div>\n'
     '      <p class="tv-global-d">TapeVault is sold outside Korea too. Start with a free 1-month trial license — every feature, no credit card — then buy an annual license. Need an invoice, a quote for several licenses, or help paying from abroad? Contact us.</p>\n'
     '    </div>\n'
     '    <div class="tv-global-btns">\n'
     '      <a href="https://tapevault.net/?lang=en#pricing" class="btn-primary" target="_top" data-track="tv_trial_en">Free 1-month trial →</a>\n'
     '      <a href="#contact" class="btn-ghost" data-track="tv_buy_contact_en">Ask about purchasing</a>\n'
     '    </div>\n'
     '  </div>\n'),
    ('</style>\n',
     '.tv-global { display: flex; align-items: center; justify-content: space-between; gap: 32px; margin: 0 0 48px; padding: 28px 32px;\n'
     '  border: 1px solid rgba(0,198,255,0.45); background: linear-gradient(90deg, rgba(0,198,255,0.08), rgba(26,94,184,0.05)); }\n'
     '.tv-global-t { font-family: var(--ff-mono); font-size: 11px; letter-spacing: 0.15em; color: var(--cyan); margin-bottom: 10px; }\n'
     '.tv-global-d { font-size: 15px; line-height: 1.75; color: var(--white); max-width: 680px; }\n'
     '.tv-global-btns { display: flex; gap: 12px; flex-shrink: 0; flex-wrap: wrap; }\n'
     '.tv-global-btns a { white-space: nowrap; }\n'
     '@media (max-width: 900px) { .tv-global { flex-direction: column; align-items: flex-start; padding: 24px 20px; margin-bottom: 32px; } }\n'
     '</style>\n'),
    # 해외 문의: 나라 칸을 더한다
    ('placeholder="hello@example.com" required>\n      </div>\n    </div>\n',
     'placeholder="hello@example.com" required>\n      </div>\n    </div>\n'
     '    <div class="field">\n'
     '      <label for="f-country">Country *</label>\n'
     '      <input id="f-country" name="Country" type="text" placeholder="e.g. Japan, Vietnam, United States" autocomplete="country-name" required>\n'
     '    </div>\n'),
    ("(body['회사·기관'] || body['이름']) + ' 문의'",
     "(body['회사·기관'] || body['이름']) + (body['Country'] ? ' (' + body['Country'] + ')' : '') + ' 문의'"),
]

# ── 번역: (한국어, 영어) ──
T = [
    # head
    ('베테랑아이티 | LTO 드라이브 & 데이터 백업 솔루션', 'Veteran IT | LTO Tape Drives, Tape Libraries & Data Archiving — Seoul, Korea'),
    ('SymplyPRO LTO 드라이브, 테이프 라이브러리, Metus 미디어 소프트웨어 공식 리셀러. 방송·공공기관·의료 데이터 백업과 아카이브 구성 상담, 견적 문의는 베테랑아이티.',
     'Authorized Symply and Metus reseller in Seoul, Korea: SymplyPRO LTO tape drives, tape libraries and Metus media software. Consultation and quotes for broadcast, public-sector and medical data backup and archiving.'),
    ('베테랑아이티 로고', 'Veteran IT logo'),
    ('<small>베테랑아이티</small>', '<small>SEOUL · KOREA</small>'),
    ('베테랑아이티 | ㈜베테랑아이티', 'Veteran IT Co., Ltd.'),
    ('㈜베테랑아이티', 'Veteran IT Co., Ltd.'),
    ('베테랑아이티', 'Veteran IT'),

    # nav · jump · footer
    ('구역 바로가기', 'Jump to section'),
    ('회사소개', 'About'),
    ('>납품실적</a>', '>Projects</a>'),
    ('>제품</a>', '>Products</a>'),
    ('>드라이브</a>', '>Drives</a>'),
    ('>라이브러리</a>', '>Libraries</a>'),
    ('>솔루션</a>', '>Why LTO</a>'),
    ('>문의</a>', '>Contact</a>'),
    ('문의하기', 'Contact'),

    # hero
    ('데이터 보호 전문기업', 'Data protection specialists'),
    ('데이터를<br><em>지킵니다.</em>', 'We protect<br><em>your data.</em>'),
    # 영어는 문장이 길어 줄바꿈(<br>)을 빼고 이어 쓴다
    ('방송·의료·국방·교육 분야의 데이터 백업 전문기업.<br>', 'Data backup specialists for broadcast, healthcare, defense and education.'),
    ('SymplyPRO LTO 드라이브부터 테이프 라이브러리까지<br>', 'From SymplyPRO LTO drives to tape libraries,'),
    ('랜섬웨어에 흔들리지 않는 오프라인 아카이브를 구축합니다.', 'we build offline archives that ransomware can’t reach.'),
    ('VETERAN IT · 베테랑아이티 · Symply · Metus 공식 리셀러', 'VETERAN IT · Seoul, Korea · Authorized Symply · Metus reseller'),
    ('Symply · Metus 공식 리셀러', 'Symply · Metus reseller'),
    ('AES-256 하드웨어 암호화', 'AES-256 hardware encryption'),
    ('AES-256 암호화', 'AES-256 encryption'),
    ('WORM 미디어', 'WORM media'),
    ('견적 · 상담 문의', 'Request a quote'),
    ('제품 라인업 →', 'View products →'),
    ('제품 구성 · 견적 상담은 무료입니다. 가격은 환율과 재고에 따라 자주 바뀌어, 문의 주시면 최신 견적을 보내드립니다.',
     'Consultation and quotes are free. Prices change often with exchange rates and stock, so contact us for a current quote.'),
    ('최신 규격 지원', 'Latest LTO generation'),
    ('LTO-10 테이프 1개 용량', 'Native capacity per LTO-10 tape'),
    ('백업 전략 지원', 'Backup strategy'),
    ('>30년<', '>30 yrs<'),
    ('테이프 보존 수명', 'Tape archive life'),

    # about
    ('전문가와의<br><em>만남</em>', 'Work with<br><em>experts</em>'),
    ('㈜베테랑아이티는 방송장비, CMS, 데이터백업에 이르기까지 폭넓은 시스템 환경을 제공합니다. 방송, 의료, 국방, 교육 등에 긴밀히 사용되며, 최첨단의 기술을 보유하려고 노력하고 있습니다.',
     'Veteran IT Co., Ltd. provides a wide range of systems, from broadcast equipment and CMS to data backup. Our solutions are used across broadcasting, healthcare, defense and education, and we keep pace with the latest technology.'),
    ('방송 · 미디어', 'Broadcast · Media'),
    ('방송 현장의 대용량 영상 데이터를 안전하고 효율적으로 아카이빙합니다.', 'Archive large volumes of broadcast video safely and efficiently.'),
    ('의료 · 연구', 'Healthcare · Research'),
    ('장기 보존이 필요한 의료 영상 및 연구 데이터를 안전하게 관리합니다.', 'Securely keep medical imaging and research data that must be retained for the long term.'),
    ('국방 · 공공', 'Defense · Public sector'),
    ('보안이 중요한 국방·공공 데이터에 오프라인 백업 솔루션을 제공합니다.', 'Offline backup for security-sensitive defense and public-sector data.'),
    ('교육 · 기관', 'Education · Institutions'),
    ('교육기관의 디지털 자산을 비용 효율적으로 장기 보존합니다.', 'Cost-effective long-term preservation of digital assets for schools and institutions.'),

    # delivery
    ('납품 실적', 'Projects'),
    ('현장에서<br><em>검증된</em> 솔루션', 'Proven<br><em>in the field</em>'),
    ('EDU-TV 납품 - SymplyPRO LTO 드라이브와 TapeVault 아카이브 시스템', 'EDU-TV installation — SymplyPRO LTO drive and TapeVault archive system'),
    ('한국무형원 납품 - SymplyPRO LTO 드라이브와 TapeVault 아카이브 시스템', 'Korea Intangible Heritage Center installation — SymplyPRO LTO drive and TapeVault archive system'),
    ('alt="SymplyPRO LTO 드라이브"', 'alt="SymplyPRO LTO drive"'),
    ('SymplyPRO LTO 드라이브 + TapeVault 아카이브 구축', 'SymplyPRO LTO drive + TapeVault archive'),
    ('한국무형원', 'Korea Intangible Heritage Center'),
    ('납품사례', 'Installation'),
    ('납품 사례', 'Installation'),
    ('※ 일부 고객사는 보안 정책에 따라 비공개로 표기합니다. 납품 레퍼런스가 필요하신 경우 직접 문의해 주세요.',
     '※ Some customers are not named because of their security policies. Contact us if you need references.'),

    # products
    ('제품 라인업', 'Product lineup'),
    ('작업실 책상 위 데스크탑부터 서버 랙까지. LTO-7부터 LTO-10까지, 필요한 연결 방식과 드라이브 수에 맞춰 고릅니다.',
     'From the desk in your edit suite to the server rack. LTO-7 through LTO-10 — choose by connection type and number of drives.'),
    ('베테랑아이티는 Symply 공식 리셀러입니다. 정품 공급부터 구성 상담까지 직접 진행합니다.',
     'Veteran IT is an authorized Symply reseller. We supply genuine products and advise on configuration ourselves.'),
    ('제품 상담 문의 →', 'Ask about products →'),
    ('데스크탑 드라이브', 'Desktop drives'),
    ('랙마운트 드라이브', 'Rackmount drives'),
    ('SymplyPRO 데스크탑 LTO 드라이브', 'SymplyPRO desktop LTO drive'),
    ('SymplyPRO XTH 듀얼 드라이브 데스크탑 LTO', 'SymplyPRO XTH dual-drive desktop LTO'),
    ('SymplyPRO XTF 풀하이트 데스크탑 LTO-10 드라이브', 'SymplyPRO XTF full-height desktop LTO-10 drive'),
    ('SymplyPRO DIT Thunderbolt 촬영 현장용 LTO 드라이브', 'SymplyPRO DIT Thunderbolt on-set LTO drive'),
    ('SymplyPRO 1U 랙마운트 LTO 드라이브', 'SymplyPRO 1U rackmount LTO drive'),
    ('SymplyPRO 2U 랙마운트 LTO 드라이브', 'SymplyPRO 2U rackmount LTO drive'),
    ('책상 위에 두고 쓰는 기본형. 컴팩트한 올메탈 케이스에 하프하이트 드라이브 1대를 담았습니다.',
     'The standard desktop model: one half-height drive in a compact all-metal enclosure.'),
    ('하프하이트 드라이브를 최대 2대까지. 케이블 없는 내부 구조라 드라이브 교체 · 추가가 쉽습니다.',
     'Up to two half-height drives. A cable-free internal design makes swapping or adding drives easy.'),
    ('풀하이트 드라이브로 LTO-10까지. 테이프 1개 최대 40TB, 400MB/s의 최상위 데스크탑 모델입니다.',
     'A full-height drive up to LTO-10. Up to 40TB per tape at 400MB/s — the top desktop model.'),
    ('촬영 현장(DIT)용. 전면 독에 2.5인치 SSD나 Atomos 캐디를 꽂아 인제스트 → 검증 → 테이프 기록을 한 대로 처리합니다.',
     'Built for on-set DIT work. Plug a 2.5" SSD or an Atomos caddy into the front dock and ingest, verify and write to tape with one unit.'),
    ('1U 공간에 하프하이트 드라이브 2대까지. 서버실 · 기계실 랙에 바로 장착합니다(랙 키트 포함).',
     'Up to two half-height drives in 1U. Mounts straight into a server-room rack (rack kit included).'),
    ('2U 공간에 풀하이트 드라이브 2대까지. LTO-10을 지원하는 Gen2 모델로 대용량 아카이브 처리량을 높입니다.',
     'Up to two full-height drives in 2U. The Gen2 model supports LTO-10 for higher archive throughput.'),
    ('<dt>드라이브</dt>', '<dt>Drives</dt>'),
    ('<dt>연결</dt>', '<dt>Interface</dt>'),
    ('<dt>최대 용량</dt>', '<dt>Max capacity</dt>'),
    ('<dt>슬롯</dt>', '<dt>Slots</dt>'),
    ('모듈당 하프하이트 3대', '3 half-height per module'),
    ('모듈당 하프하이트 6대', '6 half-height per module'),
    ('또는 풀하이트 1대', 'or 1 full-height'),
    ('또는 풀하이트 3대', 'or 3 full-height'),
    ('풀하이트 최대 24대', 'Up to 24 full-height'),
    ('하프하이트 1~2대', '1–2 half-height'),
    ('풀하이트 1~2대', '1–2 full-height'),
    ('하프하이트 1대', '1 half-height'),
    ('풀하이트 1대', '1 full-height'),
    ('Thunderbolt 3 포트 2개(TB4 · TB5 · USB4 호환), 데이지 체인 지원. SAS 포트도 함께 있어 Thunderbolt가 없는 PC에도 연결됩니다.',
     'Two Thunderbolt 3 ports (compatible with TB4, TB5 and USB4) with daisy-chaining. A SAS port is included too, for PCs without Thunderbolt.'),
    ('10GbE iSCSI 포트 2개. 네트워크로 연결해 여러 워크스테이션 · 서버에서 드라이브를 씁니다. (데스크탑은 XTH · XTF)',
     'Two 10GbE iSCSI ports. Share the drive over the network with several workstations and servers. (Desktop: XTH and XTF)'),
    ('12Gb SAS(SFF-8644)로 서버 · 워크스테이션의 SAS 카드에 직접 연결합니다.',
     'Connects directly to a SAS card in a server or workstation over 12Gb SAS (SFF-8644).'),
    ('하프하이트 · LTO-9', 'Half-height · LTO-9'),
    ('풀하이트 · LTO-10', 'Full-height · LTO-10'),
    ('테이프 1개 <b>18TB</b> (압축 45TB) · 최대 <b>300MB/s</b>', '<b>18TB</b> per tape (45TB compressed) · up to <b>300MB/s</b>'),
    ('테이프 1개 <b>30TB</b> (압축 75TB), 엔터프라이즈 미디어 <b>40TB</b> · 최대 <b>400MB/s</b>',
     '<b>30TB</b> per tape (75TB compressed), <b>40TB</b> on enterprise media · up to <b>400MB/s</b>'),
    ('3년 어드밴스 교체 보증', '3-year advance replacement warranty'),
    ('SymplyATOM2 관리 툴 무상', 'Free SymplyATOM2 management tool'),

    # library
    ('테이프 라이브러리 전체 검색', 'Search every tape'),
    ('테이프 라이브러리', 'Tape libraries'),
    ('테이프를 자동으로 교체하며 백업 · 아카이브를 무인으로 운영하는 LTO 자동화 장비. 1U 8슬롯부터 1,115슬롯 엔터프라이즈까지, 규모에 맞게 고르고 모듈을 더해 확장합니다.',
     'LTO automation that loads tapes for you, so backup and archiving run unattended. From a 1U 8-slot unit to a 1,115-slot enterprise system — pick the size you need and add modules to grow.'),
    ('구성 상담 문의 →', 'Ask about configurations →'),
    ('SymplyPRO XTL 8 1U LTO 테이프 라이브러리', 'SymplyPRO XTL 8 1U LTO tape library'),
    ('SymplyPRO XTL 24 2U LTO 테이프 라이브러리', 'SymplyPRO XTL 24 2U LTO tape library'),
    ('SymplyPRO XTL 40 3U 모듈형 LTO 테이프 라이브러리', 'SymplyPRO XTL 40 3U modular LTO tape library'),
    ('SymplyPRO XTL 80 6U 모듈형 LTO 테이프 라이브러리', 'SymplyPRO XTL 80 6U modular LTO tape library'),
    ('Symply MATTERHORN 엔터프라이즈 LTO 테이프 라이브러리', 'Symply MATTERHORN enterprise LTO tape library'),
    ('작은 공간에서 무인 백업을 시작하는 엔트리 라이브러리. 소규모 사무실 · 부서에 적합합니다.',
     'An entry-level library for unattended backup in a small footprint. Ideal for small offices and departments.'),
    ('야간 무인 백업에 맞춘 컴팩트 2U 라이브러리. 부서 · 지사 단위 백업과 아카이브에.',
     'A compact 2U library built for unattended overnight backup — for departments and branch offices.'),
    ('모듈을 쌓아 최대 640슬롯까지 늘리는 모듈형 라이브러리. 작게 시작해 필요한 만큼 확장합니다.',
     'A modular library that stacks up to 640 slots. Start small and grow as you need.'),
    ('42U 랙 하나에 최대 560슬롯. 드라이브와 용량을 함께 늘리는 엔터프라이즈 모듈형 라이브러리.',
     'Up to 560 slots in a single 42U rack. An enterprise modular library that scales drives and capacity together.'),
    ('방송국 · 데이터센터 · 공공기관의 대규모 아카이브를 위한 엔터프라이즈 라이브러리. 차세대 LTO까지 고려한 풀하이트 드라이브 구성.',
     'An enterprise library for large archives at broadcasters, data centers and public institutions. Full-height drives, ready for future LTO generations.'),
    ('iSCSI · Thunderbolt 옵션', 'iSCSI · Thunderbolt optional'),
    ('모듈당 1.6PB', '1.6PB per module'),
    ('모듈당 3.2PB', '3.2PB per module'),
    ('최대 25.6PB *', 'up to 25.6PB *'),
    ('최대 22.4PB *', 'up to 22.4PB *'),
    ('최대 1,115슬롯 (48U)', 'Up to 1,115 slots (48U)'),
    ('모든 슬롯 기본 활성 · 추가 라이선스 없음', 'All slots active — no extra licenses'),
    ('웹 원격 관리', 'Web remote management'),
    ('3년 보증', '3-year warranty'),
    ('* LTO-10 40TB 미디어 기준 비압축 용량. 사양은 제조사(Symply) 기준이며 구성에 따라 달라질 수 있습니다.',
     '* Native capacity with 40TB LTO-10 media. Specifications are the manufacturer’s (Symply) and vary by configuration.'),
    ('Veeam · Commvault · Archiware P5 등 주요 백업 · 아카이브 소프트웨어와 호환됩니다.',
     'Compatible with major backup and archive software such as Veeam, Commvault and Archiware P5.'),

    # solution
    ('LTO 기술', 'LTO technology'),
    ('왜 LTO<br><em>테이프인가?</em>', 'Why LTO<br><em>tape?</em>'),
    ('LTO 용량 비교', 'LTO capacity comparison'),
    ('랜섬웨어 완전 차단', 'Ransomware-proof'),
    ('테이프 카트리지가 드라이브에서 배출되면 완전히 오프라인 상태가 되어 네트워크 기반 위협으로부터 본질적으로 보호됩니다.',
     'Once a cartridge is ejected from the drive it is completely offline, so it is inherently safe from network-borne threats.'),
    ('저비용 대용량 보존', 'Low cost, high capacity'),
    ('디스크·플래시·클라우드 대비 GB당 비용이 월등히 저렴하며, 30년 이상의 장기 보존이 가능합니다.',
     'Far cheaper per GB than disk, flash or cloud, with an archive life of 30 years or more.'),
    ('3-2-1-1 백업 전략', '3-2-1-1 backup strategy'),
    ('WORM 미디어와 AES-256 암호화로 보안 및 규정 준수를 완벽히 지원합니다.', 'WORM media and AES-256 encryption support security and compliance requirements.'),
    ('빅데이터 아카이빙', 'Big-data archiving'),
    ('영상, 의료, 연구 데이터 등 대용량 파일의 장기 아카이빙에 가장 비용 효율적인 솔루션입니다.',
     'The most cost-effective way to archive large files — video, medical and research data — for the long term.'),

    # software
    ('Metus 소프트웨어 (INGEST · MAM)', 'Metus software (INGEST · MAM)'),
    ('Metus 소프트웨어', 'Metus software'),
    ('녹화부터<br><em>소재 관리까지</em>', 'From recording<br><em>to asset management</em>'),
    ('베테랑아이티는 Metus 공식 리셀러입니다. 정품 공급부터 도입 상담까지 직접 진행합니다.',
     'Veteran IT is an authorized Metus reseller. We supply genuine licenses and advise on deployment ourselves.'),
    ('방송 주조정실에서 Metus INGEST로 여러 채널을 녹화하는 모습', 'Recording multiple channels with Metus INGEST in a broadcast master control room'),
    ('여러 채널의 영상을 동시에 녹화 · 변환 · 스트리밍하는 방송용 인제스트 소프트웨어. 모든 조작을 한 화면에서 하고, 프레임 손실 없이 24시간 연속 운용에도 안정적으로 동작합니다.',
     'Broadcast ingest software that records, transcodes and streams many channels at once. Everything is controlled from one screen, and it runs reliably around the clock without dropping frames.'),
    ('DNxHR 녹화', 'DNxHR recording'),
    ('프레임 손실 없는<br>연속 운용', 'Continuous operation<br>with no dropped frames'),
    ('녹화 중 편집', 'Edit while recording'),
    ('도입 상담 문의', 'Ask about deployment'),
    ('멀티채널 · 멀티포맷 녹화', 'Multi-channel, multi-format recording'),
    ('SDI · HDMI · NDI · IP 입력을 여러 채널로 동시에 녹화하고, 한 입력을 여러 포맷 · 해상도로 함께 기록합니다. AJA · Blackmagic · Bluefish444 · Magewell · DELTACAST 등 캡처 카드 지원.',
     'Record SDI, HDMI, NDI and IP inputs on many channels at once, and record one input in several formats and resolutions. Supports capture cards from AJA, Blackmagic, Bluefish444, Magewell, DELTACAST and more.'),
    ('폭넓은 코덱 · 4K', 'Wide codec support · 4K'),
    ('XDCAM · XAVC · AVC-Intra · ProRes · DNxHD/HR · H.264 · H.265 · AV1 · JPEG2000 등. CPU만으로 4K ProRes · DNxHR 4채널을 동시에 녹화합니다.',
     'XDCAM, XAVC, AVC-Intra, ProRes, DNxHD/HR, H.264, H.265, AV1, JPEG2000 and more. Records four channels of 4K ProRes or DNxHR at once on the CPU alone.'),
    ('타임코드 · 멀티캠 동기화', 'Timecode · multicam sync'),
    ('LTC · VITC 타임코드를 읽어 파일에 기록하고, 멀티카메라 녹화를 같은 타임라인에 자동으로 맞춥니다. 타임코드 끊김도 감지합니다.',
     'Reads LTC and VITC timecode into the files and automatically lines up multi-camera recordings on one timeline. Timecode breaks are detected too.'),
    ('녹화가 끝나기 전에 Avid · Premiere · EDIUS에서 바로 편집을 시작합니다. 녹화 중 메타데이터 입력, Avid Interplay 체크인 지원.',
     'Start editing in Avid, Premiere or EDIUS before the recording ends. Enter metadata while recording; Avid Interplay check-in supported.'),
    ('자동 파일 관리', 'Automatic file management'),
    ('이름 규칙에 따라 자동 명명하고, 시간 · 용량 단위로 프레임 손실 없이 분할합니다. 규칙에 따라 다른 저장소로 옮기거나 네트워크 저장소에 바로 기록합니다.',
     'Names files by rule and splits them by time or size without losing frames. Moves files to other storage by rule, or records straight to network storage.'),
    ('스트리밍 · 예약 · 원격 제어', 'Streaming · scheduling · remote control'),
    ('SRT · UDP · RTP · RTMP 송출과 YouTube 라이브. 예약 녹화와 비디오 라우터 제어, 웹 컨트롤러 · Stream Deck · REST API로 원격 운용합니다.',
     'SRT, UDP, RTP and RTMP output plus YouTube Live. Scheduled recording, video router control, and remote operation from a web controller, Stream Deck or REST API.'),
    ('활용 분야', 'Used in'),
    ('방송 스튜디오 · 주조정실', 'Broadcast studios · master control'),
    ('뉴스 · 미디어 모니터링', 'News · media monitoring'),
    ('미디어 모니터링', 'Media monitoring'),
    ('아카이브 디지털화', 'Archive digitization'),
    ('연구소 · 국방 시험장', 'Research labs · defense test ranges'),
    ('Metus MAM으로 영상 소재를 관리하는 화면', 'Managing video assets in Metus MAM'),
    ('영상 소재의 등록 · 검색 · 변환 · 보호를 한곳에서 처리하는 엔터프라이즈 미디어 자산 관리(MAM) 시스템. 파일을 끌어다 놓기만 하면 등록되고, AI가 화면 속 글자와 대사, 인물을 인식해 원하는 장면을 바로 찾아줍니다.',
     'An enterprise media asset management (MAM) system that ingests, searches, transcodes and protects video assets in one place. Drag and drop files to register them; AI reads on-screen text, speech and faces so you can jump straight to the scene you need.'),
    ('OCR · 음성 인식', 'OCR · speech-to-text'),
    ('얼굴 인식', 'face recognition'),
    ('Vegas 플러그인', 'Vegas plugins'),
    ('전 세계<br>도입 고객사', 'customers<br>worldwide'),
    ('AI 검색', 'AI search'),
    ('화면 속 글자(OCR), 대사(음성 인식), 얼굴과 장면을 AI가 인식합니다. 메타데이터를 일일이 입력하지 않아도 대사 · 인물 · 장면으로 찾습니다.',
     'AI recognizes on-screen text (OCR), dialogue (speech-to-text), faces and scenes. Find footage by line, person or scene without tagging metadata by hand.'),
    ('메타데이터 · 검색', 'Metadata · search'),
    ('메타데이터 항목을 제한 없이 만들고, 검색창 하나로 찾거나 조건을 조합해 검색합니다. 자주 쓰는 검색은 저장하고, 이미지로도 찾을 수 있습니다.',
     'Create unlimited metadata fields, then search from a single box or combine conditions. Save frequent searches, or search by image.'),
    ('자동 변환 · 다양한 포맷', 'Auto-transcoding · many formats'),
    ('MXF · XDCAM · MOV · MP4 등 방송 표준 포맷과 ProRes · H.264 · AVC-Intra 등 코덱을 지원하고, 필요한 포맷으로 자동 변환합니다.',
     'Supports broadcast formats such as MXF, XDCAM, MOV and MP4 and codecs such as ProRes, H.264 and AVC-Intra, and transcodes automatically to the format you need.'),
    ('편집 프로그램 연동', 'NLE integration'),
    ('Premiere Pro · EDIUS · Vegas 플러그인으로 편집 화면 안에서 바로 소재를 찾고 가져옵니다.',
     'Plugins for Premiere Pro, EDIUS and Vegas let editors find and import assets without leaving the editor.'),
    ('세밀한 권한 관리', 'Fine-grained permissions'),
    ('프로젝트 · 폴더 · 파일, 메타데이터 항목 단위까지 사용자별로 재생 · 편집 · 다운로드 · 삭제 권한을 나눕니다.',
     'Grant play, edit, download and delete rights per user — down to project, folder, file and metadata field.'),
    ('작업 기록 · 복구', 'Audit log · recovery'),
    ('누가 언제 무엇을 했는지 모든 작업이 기록됩니다. 삭제는 휴지통에서 복구할 수 있고, 버전 관리로 변경 내역을 되돌립니다.',
     'Every action is logged: who did what, and when. Deleted items can be restored from the trash, and versioning lets you roll back changes.'),
    ('방송국', 'Broadcasters'),
    ('기업 · 공공 · 교육', 'Enterprise · public sector · education'),
    ('의료 (DICOM · HL7)', 'Healthcare (DICOM · HL7)'),
    ('후반 작업', 'Post-production'),
    ('통신 · IPTV', 'Telecom · IPTV'),

    # tapevault
    ('자체 개발 소프트웨어', 'Our own software'),
    ('베테랑아이티가 직접 개발한 Windows · macOS용 LTO 테이프 아카이브 관리 솔루션. 복잡한 테이프 관리를 직관적인 GUI로 간편하게.',
     'An LTO tape archive manager for Windows and macOS, developed in-house by Veteran IT. Complex tape management made simple with an intuitive GUI.'),
    ('공식 홈페이지 →', 'Official website →'),
    ('TapeVault 실행 화면 - 테이프 아카이브 관리 화면', 'TapeVault screenshot — tape archive management'),
    ('LTO 드라이브 자동 인식', 'Automatic LTO drive detection'),
    ('LTO-5부터 LTO-9까지 LTFS 드라이브를 자동으로 인식. 기록 · 검증 · 꺼내기를 하나의 화면에서 처리합니다.',
     'Detects LTFS drives from LTO-5 to LTO-9 automatically. Write, verify and eject from a single screen.'),
    ('FFmpeg 썸네일 자동 생성', 'Automatic FFmpeg thumbnails'),
    ('테이프에 저장된 영상 파일의 썸네일을 FFmpeg 기반으로 자동 생성. 빠른 콘텐츠 확인 및 검색 가능.',
     'Creates thumbnails for the video files on each tape with FFmpeg, so you can check and find content quickly.'),
    ('보유한 모든 테이프의 콘텐츠를 풀텍스트 검색. 원하는 파일을 수천 개의 테이프 중에서 즉시 찾아냅니다.',
     'Full-text search across every tape you own. Find the file you need among thousands of tapes in an instant.'),
    ('Windows · macOS 데스크탑 앱', 'Windows · macOS desktop app'),
    ('별도 서버 없이 Windows PC와 Mac에서 바로 실행. 설치 즉시 사용 가능.', 'Runs right on Windows PCs and Macs — no server needed. Ready to use as soon as it is installed.'),
    ('프로젝트 기반 아카이브', 'Project-based archiving'),
    ('폴더·프로젝트 단위로 테이프 아카이브 구성. 방송·영상 제작 워크플로우에 최적화된 구조.',
     'Organize tape archives by folder and project — built around broadcast and video production workflows.'),
    ('AutoLoader · 라이브러리 지원', 'Autoloader · library support'),
    ('테이프 오토로더 · 라이브러리 제어 지원(상위 플랜). 드라이브 수 제한 없이 대용량 아카이브를 자동화합니다.',
     'Controls tape autoloaders and libraries (higher plans). Automate large archives with no limit on the number of drives.'),

    # contact
    ('프로젝트를<br><em>시작하세요</em>', 'Start your<br><em>project</em>'),
    ('LTO 드라이브 도입, 데이터 백업 아키텍처 설계, 테이프 라이브러리 구축 등 어떤 문의도 환영합니다.',
     'LTO drives, backup architecture design, tape library deployments — every inquiry is welcome, including from outside Korea. Please tell us which country you are in.'),
    ('LTO 드라이브 · 테이프 라이브러리 · 데이터 백업 솔루션', 'LTO drives · tape libraries · data backup solutions'),
    ('서울시 서초구 서초대로 275<br>(중앙빌딩) 2층 202호 25A', 'Room 202 (25A), 2F, Jungang Bldg.<br>275 Seocho-daero, Seocho-gu, Seoul, Republic of Korea'),
    ('서울시 서초구 서초대로 275 중앙빌딩 2층 202호', '2F #202, Jungang Bldg., 275 Seocho-daero, Seocho-gu, Seoul, Korea'),
    ('전송에 실패했습니다. 전화(010-3332-7346)나 이메일(xantus@naver.com)로 연락 주세요.',
     'Sending failed. Please contact us by phone (+82 10-3332-7346) or email (xantus@naver.com).'),
    ('010-3332-7346', '+82 10-3332-7346'),
    ('이름, 이메일, 문의 내용을 입력해 주세요.', 'Please fill in your name, email, country and message.'),
    ('이름 *', 'Name *'),
    ('홍길동', 'Your name'),
    ('회사 · 기관', 'Company · organization'),
    ('회사·기관', 'Company'),
    ('○○방송', 'Company name'),
    ('010-0000-0000', '+00 000 0000 0000'),
    ('연락처', 'Phone'),
    ('이메일 *', 'Email *'),
    ('문의 유형', 'Inquiry type'),
    ('구매 · 견적', 'Purchase · quote'),
    ('제품 · 구성 상담', 'Product · configuration advice'),
    ('기술 지원 · A/S', 'Technical support · service'),
    ('기타 문의', 'Other'),
    ('관심 제품', 'Product of interest'),
    ('선택해 주세요', 'Select…'),
    ('LTO 드라이브 (데스크톱 · 랙마운트)', 'LTO drive (desktop · rackmount)'),
    ('LTO 테이프 미디어', 'LTO tape media'),
    ('기타 · 아직 모름', 'Other · not sure yet'),
    ('// 사용 환경 — 아는 만큼만 적어 주세요. 맞는 연결 방식과 구성을 정확히 안내드릴 수 있습니다.',
     '// Your setup — fill in whatever you know. It helps us recommend the right connection and configuration.'),
    ('연결할 컴퓨터 운영체제', 'Host computer OS'),
    ('운영체제 버전', 'OS version'),
    ('운영체제', 'OS'),
    ('아직 모름 · 여러 대', 'Not sure · several'),
    ('컴퓨터 형태', 'Computer type'),
    ('데스크탑 · 워크스테이션', 'Desktop · workstation'),
    ('Mac 종류', 'Mac type'),
    ('Apple 실리콘 (M1 ~ M4)', 'Apple silicon (M1–M4)'),
    ('Mac 모델', 'Mac model'),
    ('연결 방식', 'Connection'),
    ('SAS (데스크탑 · 서버)', 'SAS (desktop · server)'),
    ('Thunderbolt · USB4 (노트북 · Mac)', 'Thunderbolt · USB4 (laptop · Mac)'),
    ('네트워크 (Ethernet)', 'Network (Ethernet)'),
    ('모름 · 추천 원함', 'Not sure · please recommend'),
    ('보관할 데이터 용량', 'Data to archive'),
    ('데이터 용량', 'Data size'),
    ('10TB 미만', 'Under 10TB'),
    ('200TB 이상', '200TB or more'),
    ('필요 수량', 'Quantity'),
    ('예: 드라이브 1대, 테이프 20개', 'e.g. 1 drive, 20 tapes'),
    ('희망 시기', 'Timeline'),
    ('급함 (2주 이내)', 'Urgent (within 2 weeks)'),
    ('1개월 이내', 'Within 1 month'),
    ('3개월 이내', 'Within 3 months'),
    ('예산 · 일정 검토 중', 'Still planning budget · schedule'),
    ('문의 내용 · 기타 요청사항 *', 'Message *'),
    ('문의 내용', 'Message'),
    ('궁금한 점이나 요청사항을 자유롭게 적어 주세요.', 'Tell us what you need.'),
    ('예: 사용 중인 장비(드라이브 모델, 백업 프로그램), 기존 테이프 세대, 원하는 백업 방식, 설치 지역 등',
     'e.g. current equipment (drive model, backup software), tape generation, preferred backup method, installation site'),
    ('가격은 환율과 재고에 따라 자주 바뀌어 홈페이지에 싣지 않습니다. 문의 주시면 구성에 맞춘 최신 견적을 보내드립니다.',
     'Prices change often with exchange rates and stock, so we don’t list them here. Contact us for an up-to-date quote for your configuration.'),
    ('제출하기', 'Send'),
    ('보내는 중...', 'Sending...'),
    ('[베테랑아이티 홈페이지] ', '[Veteran IT website · EN] '),
    ("' 문의'", "' inquiry'"),
    ('문의가 접수되었습니다. 확인 후 빠르게 연락드리겠습니다.', 'Thank you — your inquiry has been received. We’ll get back to you soon.'),
    ('옆으로 밀어 보세요 → ', 'Swipe → '),
    (' — 권장', ' — recommended'),
    ('노트북에는 SAS 카드를 직접 꽂을 수 없어 Thunderbolt 연결을 권장합니다.', 'A laptop can’t take a SAS card, so we recommend Thunderbolt.'),
    ('노트북은 Thunderbolt 연결을 권장합니다. USB-C 단자라도 Thunderbolt가 아닐 수 있으니, 노트북 모델명을 문의 내용에 적어 주시면 확인해 드립니다.',
     'We recommend Thunderbolt for laptops. Not every USB-C port is Thunderbolt — put your laptop model in the message and we’ll check.'),
    ('Mac은 Thunderbolt 연결을 권장합니다.', 'We recommend Thunderbolt for Macs.'),
    ('데스크탑은 SAS 연결을 권장합니다. SAS 카드(PCIe)가 필요하며, 없으시면 함께 견적해 드립니다.',
     'We recommend SAS for desktops. It needs a SAS card (PCIe); if you don’t have one, we’ll include it in the quote.'),
    ('서버는 SAS 연결을 권장합니다. SAS 카드가 없으시면 함께 견적해 드립니다.',
     'We recommend SAS for servers. If you don’t have a SAS card, we’ll include one in the quote.'),
    ('데스크탑은 SAS, 노트북은 Thunderbolt 연결을 권장합니다.', 'We recommend SAS for desktops and Thunderbolt for laptops.'),
    ('☎ 전화 상담', '☎ Call us'),
    ('견적 문의', 'Get a quote'),
    ('alt="로고"', 'alt="Veteran IT logo"'),
    # 폼 값 (스크립트가 같은 값으로 비교한다)
    ('데스크탑', 'Desktop'),
    ('노트북', 'Laptop'),
    ('서버', 'Server'),
    ('모름', 'Not sure'),
    ('예: ', 'e.g. '),
    ('이름', 'Name'),
]

HANGUL = re.compile('[\uac00-\ud7a3\u3131-\u318e\u3200-\u321e]')


def strip_comments(s):
    s = re.sub(r'<!--.*?-->', lambda m: '\n' * m.group().count('\n'), s, flags=re.S)
    s = re.sub(r'/\*.*?\*/', lambda m: '\n' * m.group().count('\n'), s, flags=re.S)
    s = re.sub(r'(^|[\s;{}(])//[^\n]*', r'\1', s)
    return s


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    src = SRC.read_text(encoding='utf-8').replace('\r\n', '\n')
    out = src

    # 한국어판 전용: 자동 이동 스크립트와 안내 주석은 빼기
    out, n = re.subn(r'<!-- 영어판 .*?-->\n', '', out)
    assert n == 1, 'build_en 안내 주석을 못 찾음'
    out, n = re.subn(r'<!-- lang-redirect.*?<!-- /lang-redirect -->\n', '', out, flags=re.S)
    assert n == 1, 'lang-redirect 블록을 못 찾음'

    problems = []
    for a, b in FIXED:
        if a not in out:
            problems.append('고정 바꿈 대상 없음: ' + a[:70])
        out = out.replace(a, b)

    unused = []
    for a, b in sorted(T, key=lambda p: -len(p[0])):
        if a not in out:
            unused.append(a)
        out = out.replace(a, b)

    # 남은 한국어 (주석 제외)
    check = strip_comments(out)
    for w in ALLOWED_HANGUL:
        check = check.replace(w, '')
    left = [(i, l.strip()) for i, l in enumerate(check.split('\n'), 1) if HANGUL.search(l)]
    for i, l in left:
        problems.append(f'번역 없음 (en/index.html {i}행): {l[:110]}')

    if problems:
        print('\n'.join(problems))
        sys.exit(1)

    header = '<!-- 자동 생성: tools/build_en.py 가 index.html 에서 만든다. 이 파일은 직접 고치지 말 것 -->\n'
    out = out.replace('<!DOCTYPE html>\n', '<!DOCTYPE html>\n' + header, 1)
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(out, encoding='utf-8', newline='\n')
    print(f'en/index.html 저장 ({len(out):,} bytes)')
    if unused:
        print('참고 — 지금 페이지에 없는 번역 (지워도 됨):')
        for a in unused:
            print('  ', a[:70])


if __name__ == '__main__':
    main()
