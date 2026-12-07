# Quickstart — 청첩장 리마스터 검증

저장소 루트에서 실행한다. Python 3.11과 `uv`, 개발자 도구가 있는 Chrome을 준비한다. 아래 화면 검사는 데스크톱 Chrome의 기기 에뮬레이션으로 할 수 있다. 실기기에서만 확인할 수 있는 항목은 [4절](#4-실기기에서-아직-확인하지-못한-것)에 따로 모았다.

## 1. 단위 테스트

```sh
uv run --no-cache --python 3.11 python -m unittest discover -s tests -v
uv run --no-cache --python 3.11 --with-requirements scripts/requirements-publish.txt python -m unittest discover -s tests -v
```

두 명령 모두 마지막 줄에 `OK`가 나와야 한다. 첫 번째 명령은 추가 패키지 없이 실행하므로 최적화 도구가 필요한 테스트를 `skipped`로 건너뛴다. 두 번째 명령은 고정한 버전의 Pillow, fontTools, brotli를 설치해 모든 테스트를 실행한다. 테스트는 이미지 크기 읽기, 갤러리 줄 나누기, 캘린더 파일, 화면에 표시되는 값, 게시 번들의 썸네일·폰트·대체 경로를 확인한다.

## 2. 미리보기와 내용 대조

```sh
uv run --no-cache --python 3.11 python scripts/generate_invitation.py
git status --short
git diff 2cae05a -- invitation.json
uv run --no-cache --python 3.11 python -m http.server 8000 --bind 127.0.0.1
```

작업 중인 변경이 없고 셸에 `NAVER_MAP_CLIENT_ID`와 `TMAP_PUBLIC_APP_KEY`가 설정되지 않은 상태에서 실행하면 `git status --short`는 아무것도 표시하지 않아야 한다. 커밋된 `index.html`과 그 옆의 `wedding.ics`가 생성 결과와 같다는 뜻이다. `git diff 2cae05a -- invitation.json`은 리마스터 이전 커밋과 비교해 `share_photo` 한 줄만 추가됐음을 보여준다.

`http://localhost:8000/`에서 이름, 혼주 성함, 예식 일시, 예식장, 주소, 교통 안내, 계좌를 확정 자료와 대조한다. 섹션은 표지, Invitation, Gallery, Date, Location, 마음 전하실 곳, 공유 순서여야 한다. 표지에는 사진, 손글씨, 날짜만 있어야 한다.

## 3. 게시 번들

최적화 도구를 설치한 번들, 설치하지 않은 번들, 잘못된 네이버 지도 Client ID로 만든 번들을 같은 임시 폴더에 만든다. 게시용 출력 경로는 아직 없는 폴더여야 하고 그 상위 폴더는 있어야 한다. 서버는 직전 미리보기 서버를 종료한 뒤 실행한다.

```sh
wedding_preview_dir="$(mktemp -d)"
uv run --no-cache --python 3.11 --with-requirements scripts/requirements-publish.txt python scripts/generate_invitation.py --publish-dir "$wedding_preview_dir/wedding"
uv run --no-cache --python 3.11 python scripts/generate_invitation.py --publish-dir "$wedding_preview_dir/wedding-plain"
NAVER_MAP_CLIENT_ID=invalid-client-id uv run --no-cache --python 3.11 python scripts/generate_invitation.py --publish-dir "$wedding_preview_dir/wedding-naver"
du -sh "$wedding_preview_dir"/*
cat "$wedding_preview_dir/wedding/wedding.ics"
uv run --no-cache --python 3.11 python -m http.server 8000 --bind 127.0.0.1 --directory "$wedding_preview_dir"
```

- 첫 번째 생성은 안내 없이 `청첩장을 생성했습니다.`만 표시한다. 두 번째와 세 번째 생성은 ‘사진 최적화 건너뜀’, ‘폰트 최적화 건너뜀’ 안내를 표시하고 성공한다. 두 안내가 첫 번째 생성에서 나오면 최적화 도구가 설치되지 않은 것이다.
- `du -sh`에서 최적화한 `wedding`이 가장 크다. 썸네일이 추가되기 때문이다. 하객이 내려받는 양은 반대로 줄어든다. 측정한 디스크 크기는 `main`으로 만든 원본 번들 3.2 MB, 리마스터 번들 5.4 MB다. 원본 번들은 위 명령으로 만들어지지 않는다. 위 명령의 `wedding-plain`은 리마스터를 최적화 없이 만든 번들이라 원본 번들과 크기가 다르다.
- `wedding.ics`의 `DTSTART`와 `DTEND`는 UTC로 적혀 있다. 2027-03-27 14:30 예식은 `DTSTART:20270327T053000Z`, `DTEND:20270327T070000Z`다.

`http://localhost:8000/wedding/`, `http://localhost:8000/wedding-plain/`, `http://localhost:8000/wedding-naver/`를 열어 아래를 확인한다. `/wedding/` 아래에서 열면 GitHub Pages의 프로젝트 경로와 같은 조건에서 상대 경로를 확인할 수 있다.

| 검증 | 방법과 기대 결과 |
| --- | --- |
| 화면 크기 | 개발자 도구의 기기 툴바에서 320×568, 360×640, 375×553, 390×664, 390×844, 412×915, 430×932와 데스크톱 1440×900을 차례로 연다. 가로 스크롤이 없고, 표지의 손글씨와 날짜가 스크롤 없이 첫 화면에 보이며, 폭 430픽셀에서도 화면 양옆에 다른 색 띠가 없어야 한다. 데스크톱에서는 480픽셀 폭의 기둥 뒤에 흐린 표지 사진이 깔린다. |
| 내용 | `/wedding/`과 `/wedding-plain/`의 글자와 사진 순서가 같아야 한다. 두 번들은 최적화 여부만 다르다. |
| 갤러리 | 폭 390픽셀에서 3·2·3장 줄, 가로 사진 한 줄, 2·3·2장 줄 순서로 16장이 모두 보인다. 사진을 눌러 확대 보기를 열고 이전·다음 버튼, 좌우 방향키, Esc 키로 조작한다. 기기 툴바의 터치 에뮬레이션에서 좌우로 밀어 넘기고 아래로 쓸어 닫는다. 닫은 뒤 키보드 포커스가 누른 사진에 있어야 한다. |
| 복사와 패널 | 주소 복사와 계좌 복사를 누르면 화면 아래에 알림이 잠시 나온다. 붙여넣은 값이 화면의 주소, 계좌번호와 같아야 한다. 교통 안내와 계좌 패널을 열고 닫는다. |
| 공유 | `http://localhost:8000/wedding/` 맨 아래의 ‘청첩장 공유하기’를 누른다. 기기 공유 창을 띄우는 브라우저에서는 공유 창이 열린다. 공유 창이 없는 브라우저에서는 페이지 주소를 복사하고 ‘청첩장 주소를 복사했어요.’ 알림을 보여준다. 복사도 할 수 없으면 주소 입력칸과 ‘아래 주소를 복사해 주세요.’ 안내가 나온다. |
| 캘린더 | ‘캘린더에 추가’를 열어 ‘Google 캘린더’가 한국 시간 3월 27일 오후 2:30~4:00 일정 화면을 열고, ‘Apple · 기타 캘린더’가 `wedding.ics`를 내려받거나 여는지 확인한다. |
| 지도 | 로컬에는 네이버 지도 Client ID가 없으므로 `/wedding/`은 OpenStreetMap 지도를 표시한다. `/wedding-naver/`은 네이버 지도 인증에 실패한 뒤 OpenStreetMap 지도로 넘어가야 한다. 개발자 도구 네트워크 패널에서 `leaflet.js`는 Location 영역에 가까워진 뒤에 요청된다. |
| 동작 줄이기·자바스크립트 끔 | 개발자 도구의 Rendering 패널에서 `prefers-reduced-motion: reduce`를 에뮬레이션하면 표지와 섹션의 움직임 없이 내용이 바로 보인다. 명령 메뉴의 ‘Disable JavaScript’로 자바스크립트를 끄고 새로고침해도 모든 내용을 읽을 수 있다. |
| 터치 영역과 포커스 | 버튼과 링크의 터치 영역이 가로와 세로 각각 최소 44 CSS 픽셀인지 요소 검사로 확인한다. 지도 안의 확대·축소 버튼과 지도 출처 표기 링크는 지도 라이브러리의 것이라 제외한다(원본과 같다). Tab 키로 이동할 때 포커스가 보여야 한다. |
| 전송량 | 네트워크 패널에서 ‘Disable cache’를 켜고 `/wedding/`과 `/wedding-plain/`을 각각 새로고침해 전송량을 비교한다. 끝까지 스크롤한 뒤에도 비교한다. 갤러리는 원본 사진이 아니라 `-320.webp`처럼 폭이 붙은 썸네일을 요청해야 한다. |

`python -m http.server`는 HTTP/1.1이고 텍스트를 압축하지 않으므로 여기서 잰 전송량과 Lighthouse 수치는 [스펙](spec.md#success-criteria-mandatory)의 측정값과 다르다. 두 번들 사이의 상대 비교에만 쓴다. 스펙의 수치는 HTTP/2와 gzip을 쓰는 로컬 서버에서 원본과 리마스터를 같은 조건으로 잰 것이다. 같은 기준으로 비교하려면 게시 뒤 GitHub Pages 주소에서 Lighthouse(모바일)를 실행해, 2026-12-07에 같은 주소에서 잰 원본 값 73 / 100 / 96 / 100, FCP 3.2초, LCP 5.6초, 2,513 KiB와 비교한다. LCP를 비교할 때는 측정 요소가 바뀌었다는 점에 주의한다. 원본에서는 표지 사진이 LCP 요소다. 리마스터에서는 표지가 화면 전체를 채우고 Chrome은 화면 전체를 덮는 이미지를 LCP에서 제외하므로 붉은 손글씨 이미지가 LCP 요소가 된다. 따라서 두 LCP 값은 같은 요소를 잰 것이 아니다.

## 4. 실기기에서 아직 확인하지 못한 것

이 작업은 실기기와 카카오톡을 쓸 수 없는 환경에서 진행했다. 아래 항목은 헤드리스 Chrome 에뮬레이션으로만 확인했거나 확인하지 못했다. 게시 전후에 iPhone과 Android에서 확인해야 한다.

- 카카오톡 인앱 브라우저에서의 공유 버튼, `wedding.ics` 열기, 링크 미리보기 카드의 실제 모습.
- 인앱 브라우저에서 ‘Google 캘린더’ 링크가 새 탭(`target="_blank"`)으로 열리는 동작.
- 이미 메신저에 공유한 링크는 메신저가 미리보기를 다시 가져오기 전까지 예전 미리보기 이미지를 계속 보여줄 수 있다.
- 실제 iPhone·Android에서의 갤러리 스와이프·핀치 줌(에뮬레이션된 터치로만 확인), 구형 iOS(15.4~17.4)에서의 줄바꿈과 패널 애니메이션.
- 길찾기 앱 연결(코드는 그대로이며 원본 스펙 003의 미검증 항목과 같음). 확인 방법은 [길찾기 검증 절차](../003-add-map-directions/quickstart.md)를 따른다.
- 게시 도메인에서의 네이버 지도(로컬과 포크 도메인에서는 인증이 실패해 OpenStreetMap으로 넘어가는 경로만 확인됨).

실기기에서 볼 때는 신뢰하는 로컬 네트워크에서만 3절의 서버를 모든 주소에 바인딩해 실행하고, 휴대폰에서 `http://<PC의 LAN 주소>:8000/wedding/`을 연다. 이 서버는 같은 네트워크의 누구나 열 수 있으므로 확인이 끝나면 바로 종료한다.

```sh
uv run --no-cache --python 3.11 python -m http.server 8000 --bind 0.0.0.0 --directory "$wedding_preview_dir"
```

LAN 주소의 `http://` 페이지는 보안 컨텍스트가 아니어서 브라우저가 클립보드와 기기 공유를 막는다. 이때 주소·계좌 복사 버튼은 해당 글자를 선택하고 ‘선택된 … 복사해 주세요.’ 안내를, 공유 버튼은 주소 입력칸을 보여준다. 복사 알림과 공유 창은 게시 도메인(`https://`)에서 확인한다. 링크 미리보기 카드와 네이버 지도는 게시 도메인에서만 확인할 수 있으므로 게시 뒤에 카카오톡으로 청첩장 주소를 보내 카드에 두 사람의 얼굴이 잘리지 않고 나오는지, 네이버 지도가 표시되는지 확인한다.
