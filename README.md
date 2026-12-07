# 모바일 청첩장

저장소 루트의 [invitation.json](invitation.json)을 수정한 뒤 생성 명령을 실행합니다. 이름, 예식 일시, 장소, 길찾기 링크, 표지 사진과 배경색이 `index.html`에 반영됩니다.

| 입력 항목 | 입력 예시 |
| --- | --- |
| `status` | 초안 검토 중에는 `"draft"` |
| `share_title` | 링크 공유 미리보기와 브라우저 탭에 표시할 제목. 비워 두면 신랑·신부 이름으로 기본 제목을 만듭니다. |
| `share_description` | 링크 공유 미리보기에서 제목 아래에 나오는 설명. 비워 두면 예식 일시와 장소를 표시합니다. |
| `share_photo` | 선택 항목. 링크 공유 미리보기에 쓸 가로 사진의 상대 경로 `"assets/share.jpg"`. JPG 또는 PNG만 사용할 수 있으며, 비워 두면 표지 사진을 사용합니다. |
| `background_color` | 청첩장 본문의 배경색. `"#fdfdfd"`처럼 6자리 색상 코드를 입력합니다. |
| `cover_title_font` | ‘Our Wedding Day’ 서체. `"blacksword"` 또는 `"qillsey-einstein"`을 입력합니다. 기본값은 `"qillsey-einstein"`입니다. [Blacksword 제작자 안내](https://www.dafont.com/blacksword.font) |
| `cover_title_scale` | ‘Our Wedding Day’ 크기 배율. `1`이 기본 크기이며 `0.5`부터 `1.3`까지 입력할 수 있습니다. |
| `cover_title_bold` | `true`는 제목의 획을 굵게 표시하고, `false`는 원래 굵기로 표시합니다. 기본값은 `false`입니다. |
| `groom_name`, `bride_name` | `"예시 신랑"`, `"예시 신부"` |
| `groom_father_name`, `groom_mother_name` | 신랑 아버지와 어머니 성함 |
| `bride_father_name`, `bride_mother_name` | 신부 아버지와 어머니 성함 |
| `groom_phone`, `bride_phone` | 청첩장 하단의 신랑 측·신부 측 전화번호. 예시 형식 `"010-0000-0000"` |
| `groom_account`, `bride_account` | 신랑 측·신부 측 계좌 정보. 각 항목의 `bank`에 은행명, `number`에 계좌번호, `holder`에 예금주를 입력합니다. 계좌번호는 앞자리 0을 유지하도록 큰따옴표로 감쌉니다. |
| `date`, `time` | 예식장 현지 날짜와 24시간제 시작 시각 `"2027-03-13"`, `"14:30"` |
| `venue_name`, `venue_address` | `"예시 웨딩홀"`, `"예시 주소"` |
| `directions` | 예식장 좌표, 대표 지도 이미지와 서비스별 장소 링크 |
| `cover_photo` | 표지에 사용할 사진의 상대 경로 `"assets/gallery/우리 사진.jpg"`. JPG, PNG, WebP 사용 가능. `share_photo`가 비어 있으면 링크 공유 미리보기에도 이 사진을 사용합니다. |
| `gallery_order` | 선택 항목. 공개할 갤러리 사진 경로를 표시 순서대로 배열에 입력합니다. |
| `venue_hall`, `venue_floor` | 선택 항목 `"예시 홀"`, `"2층"` |
| `subway`, `car`, `bus` | 지하철·자차·버스 이용 안내. 여러 줄은 문자열 안에 `\n`을 넣어 구분합니다. 빈 문자열이면 해당 안내를 생략합니다. |
| `parking`, `shuttle` | 지도 버튼 아래에 표시할 주차와 셔틀 안내. 여러 줄은 문자열 안에 `\n`을 넣어 구분합니다. |
| `shuttle_photo` | 선택 항목. `"assets/shuttle-stop.jpg"`처럼 탑승지 사진의 상대 경로를 입력하면 셔틀 안내 아래에서 눌러 볼 수 있습니다. |
| `cover_photo_alt` | 선택 항목 `"예식장 정원에서 촬영한 웨딩 사진"` |

부모님 성함, 연락처, 계좌 정보, 주차·셔틀 안내는 공개할 내용만 입력하세요. 빈 항목은 화면에 표시되지 않습니다.

## 갤러리에 사진 추가

갤러리에 공개할 JPG, JPEG, PNG, WebP 사진을 `assets/gallery/`에 넣고 청첩장을 다시 생성합니다. `gallery_order`에 공개할 사진과 순서를 지정할 수 있습니다. 이 항목을 생략하면 하위 폴더를 포함한 모든 사진을 파일명 사전순으로 보여줍니다. 영문 대소문자는 정렬에서 구분하지 않습니다. 대표 지도와 셔틀 탑승지 사진은 `assets/`에 따로 둡니다.

`assets/gallery/`에 사진이 없으면 갤러리 영역을 생략합니다. 기존 `gallery_photos`를 사용하던 입력에서는 사진별 `alt` 설명을 계속 읽습니다. 기본 설명은 ‘웨딩 사진 1’처럼 표시 순서에 따라 붙습니다.

인사말과 예식 일정 사이의 갤러리에 모든 사진을 표시 순서대로 보여줍니다. 생성기가 사진의 가로·세로 크기를 읽어 줄을 나눕니다.

- 너비가 높이의 1.2배 이상인 가로 사진은 한 줄을 혼자 쓰고 3:2 비율로 표시합니다.
- 가로 사진 사이에 이어지는 세로 사진은 3장 줄과 2장 줄로 나누고, 칸은 3:4 비율로 표시합니다. 2장 줄은 묶음 안에서 대칭이 되는 자리에 둡니다. 세로 사진이 한 장만 이어지면 한 줄 전체를 4:5 비율로 씁니다.
- 칸에 맞추느라 사진의 가장자리가 일부 잘릴 수 있습니다. 사진을 누르면 확대 보기에서 전체 비율로 볼 수 있습니다.

확대 보기에서는 좌우로 밀어 이전·다음 사진으로 넘기고, 아래로 쓸어 내려 닫을 수 있습니다. 이전·다음 버튼, 좌우 방향키, Esc 키도 그대로 동작하며 화면 위에 ‘3 / 16’처럼 현재 위치를 표시합니다. 사진이 한 장이면 넘기기 버튼을 숨기고 밀기 동작을 쓰지 않습니다.

아래 생성 명령으로 사진과 순서를 미리 봅니다. 게시 명령은 표지와 갤러리에 표시할 사진을 게시 번들에 담고, 최적화 도구가 있으면 갤러리 칸 크기에 맞는 썸네일을 함께 만듭니다.

## 캘린더에 추가

예식 일정의 카운트다운 아래 ‘캘린더에 추가’를 누르면 두 링크가 나옵니다. ‘Google 캘린더’는 일정이 채워진 Google 캘린더 화면을 열고, ‘Apple · 기타 캘린더’는 `index.html` 옆에 함께 생성되는 일정 파일 `wedding.ics`를 엽니다. 일정에는 `date`, `time`의 한국 시간, 신랑·신부 이름, 예식장과 주소, 청첩장 주소가 들어갑니다.

일정 길이는 90분입니다. 바꾸려면 [scripts/calendar_event.py](scripts/calendar_event.py)의 `CEREMONY_MINUTES` 값을 고친 뒤 다시 생성합니다.

미리보기용으로 저장소 루트에 생기는 `wedding.ics`는 `index.html`과 함께 커밋합니다. 저장소를 받은 직후에도 커밋된 `index.html`의 ‘Apple · 기타 캘린더’ 링크가 열리도록 하기 위해서입니다. 게시 번들에는 생성할 때마다 새로 들어갑니다.

## 폰트

폰트 파일과 라이선스 문서는 `assets/fonts/`에 함께 둡니다. 원본 위치와 WOFF2로 변환한 명령은 [assets/fonts/SOURCES.md](assets/fonts/SOURCES.md)에 있습니다.

| 파일 | 서체 | 쓰는 곳 | 라이선스 |
| --- | --- | --- | --- |
| `gowun-dodum.woff2` | 고운돋움 | 안내 문구, 버튼, 주소, 교통 안내 | SIL Open Font License 1.1 — `gowun-dodum-OFL.txt` |
| `gowun-batang.woff2` | 고운바탕 | 인사말, 혼주와 신랑·신부 이름, 예식 일시, 예식장 이름, 한글 섹션 제목 | SIL Open Font License 1.1 — `gowun-batang-OFL.txt` |
| `cormorant-garamond-500.woff2`, `cormorant-garamond-500-italic.woff2` | Cormorant Garamond 500, 500 Italic | 영문 섹션 이름, 표지 날짜, 달력과 카운트다운 숫자 | SIL Open Font License 1.1 — `cormorant-garamond-OFL.txt` |

‘Our Wedding Day’ 손글씨는 폰트가 아니라 `assets/cover-title*.webp` 이미지로 표시합니다.

## 오시는 길 설정

`directions`에 도로명 주소와 대조한 위도 `latitude`와 경도 `longitude`, `assets/` 아래의 대표 지도 `map_image`, 네이버 지도 장소 상세 링크 `naver_place_url`을 입력합니다. 대표 지도는 PNG 또는 WebP를 사용합니다. 카카오맵 길찾기 링크는 예식장 이름과 좌표에서 생성합니다.

오시는 길 영역이 보이면 예식장 핀이 있는 지도를 불러옵니다. `NAVER_MAP_CLIENT_ID`가 설정되어 있으면 네이버 지도를 먼저 불러옵니다. 설정이 없거나 네이버 지도를 불러오지 못하면 Leaflet과 OpenStreetMap을 사용합니다. 지도를 불러오는 중이거나 두 지도를 불러올 수 없는 경우에는 대표 지도를 표시합니다.

네이버 클라우드 [Maps Application](https://guide.ncloud-docs.com/docs/application-maps-app-vpc)에서 Dynamic Map을 선택하고 Web 서비스 URL에 `https://usan96.github.io`를 등록합니다. 로컬 미리보기에 사용할 주소도 포트 없이 등록합니다. 인증 정보의 **Client ID**를 GitHub 저장소의 Actions 변수 `NAVER_MAP_CLIENT_ID`에 설정합니다. 로컬 미리보기에서는 같은 이름의 환경 변수를 생성 명령에 전달합니다. Client ID는 브라우저에 전달되며 Client Secret은 사용하지 않습니다. 대표 계정의 무료 범위로 제한하려면 Maps의 한도 설정에서 일별·월별 한도와 초과 사용 비허용을 확인합니다.

T맵 앱의 예식장 장소 상세에서 복사한 공유 링크는 `tmap_place_url`에 입력합니다. 공유 링크로 앱에 목적지를 넘길 수 없다면 T맵의 공식 경로 호출에 사용할 수 있는 공개 웹용 프로젝트 키를 `TMAP_PUBLIC_APP_KEY`로 설정합니다. 로컬에서는 생성 명령의 환경 변수로, GitHub Pages에서는 Actions 변수로 전달합니다. 이 키는 생성된 HTML에 보이므로 공개 웹 사용과 범위 제한이 확인된 키만 사용합니다.

T맵 연결값이 없는 초안은 T맵 버튼을 눌렀을 때 주소와 다른 지도 서비스를 안내합니다. 게시용 생성에는 T맵 장소 링크 또는 공식 경로 호출 설정이 필요합니다. 기존 `directions_url`만 가진 파일은 기존 링크로 미리 볼 수 있으며, 게시하려면 새 지도 설정을 입력하고 예시 링크를 삭제합니다.

예식장이 바뀌면 주소, 좌표, 지도 이미지와 장소 링크를 함께 바꿉니다. 대표 지도 핀과 세 서비스의 도착점이 같은 건물을 가리키는지 확인합니다. 자세한 방법은 [길찾기 검증 절차](specs/003-add-map-directions/quickstart.md)에 있습니다.

## 생성 및 미리보기

저장소 루트에서 실행합니다.

```sh
uv run --no-cache --python 3.11 python scripts/generate_invitation.py
uv run --no-cache --python 3.11 python -m http.server 8000 --bind 127.0.0.1
```

`http://localhost:8000/`에서 확인합니다. 정보를 바꿀 때마다 첫 번째 명령을 다시 실행하고 브라우저를 새로고침합니다. Python 3.11 이상이 설치되어 있다면 `python3 scripts/generate_invitation.py`로도 생성할 수 있습니다.

생성에 실패하면 터미널에 표시된 항목과 이유를 확인해 입력을 고친 뒤 같은 명령을 다시 실행합니다. 기존 미리보기는 마지막으로 성공한 내용을 표시합니다.

미리보기는 원본 사진, 전체 폰트와 `styles.css`를 그대로 참조하므로 추가 패키지가 필요하지 않습니다. 게시 번들을 가볍게 만드는 최적화 도구는 선택 사항이며 [scripts/requirements-publish.txt](scripts/requirements-publish.txt)에 버전을 고정해 두었습니다. Pillow는 갤러리 썸네일과 사진 자리 배경색을 만들고 셔틀 탑승지 사진을 폭 1200픽셀 WebP로 줄입니다. fontTools와 brotli는 페이지에 쓰인 글자만 남긴 폰트를 만듭니다. 게시용 생성은 스타일시트를 페이지 안에 넣습니다.

## 테스트

생성기의 단위 테스트는 표준 `unittest`로 작성했으며 `tests/`에 있습니다. 저장소 루트에서 실행합니다.

```sh
uv run --no-cache --python 3.11 python -m unittest discover -s tests -v
uv run --no-cache --python 3.11 --with-requirements scripts/requirements-publish.txt python -m unittest discover -s tests -v
```

첫 번째 명령은 추가 패키지 없이 실행하며 최적화 도구가 필요한 테스트는 건너뜁니다. 두 번째 명령은 최적화 도구를 설치해 모든 테스트를 실행합니다. 화면과 게시 번들을 확인하는 절차는 [리마스터 검증 절차](specs/004-remaster-invitation/quickstart.md)에 있습니다.

## GitHub Pages 게시

1. 확정한 정보를 입력하고 웨딩 사진을 `assets/gallery/`에 넣습니다. 모바일과 데스크톱의 로컬 미리보기에서 이름, 일시, 장소, 사진을 확정 자료와 대조하고 길찾기 링크가 같은 예식장으로 열리는지 확인합니다.
2. `status`를 `"confirmed"`로 바꾸고 다시 생성합니다. 아래 명령으로 게시에 사용할 파일을 로컬에서도 준비할 수 있습니다.

   ```sh
   uv run --no-cache --python 3.11 --with-requirements scripts/requirements-publish.txt python scripts/generate_invitation.py --publish-dir _site
   ```

   게시용 출력 경로는 아직 존재하지 않는 디렉터리를 지정합니다. 예시 예식 정보가 남아 있으면 게시용 생성이 실패합니다.

   최적화 도구 없이 `--with-requirements` 옵션을 빼고 실행해도 게시 번들이 만들어집니다. 이때는 원본 사진과 전체 폰트를 그대로 넣고 터미널에 ‘사진 최적화 건너뜀’, ‘폰트 최적화 건너뜀’ 안내를 표시합니다. 화면은 같지만 하객이 내려받는 용량이 커지고, 리마스터 이전의 청첩장(원본)보다도 무거워집니다. 커밋 “perf: prioritise the first view and trim late assets” 시점에 잰 값으로 페이지를 열기만 해도 2,376,372 B(원본 2,323,702 B), 끝까지 스크롤하면 3,260,301 B(원본 2,652,257 B)를 내려받습니다. 전체 폰트 파일 네 개를 그대로 보내기 때문입니다(전송량 1,047,306 B). 측정 방법은 [스펙](specs/004-remaster-invitation/spec.md#success-criteria-mandatory)의 SC-003과 같습니다. 반대로 최적화한 게시 번들은 썸네일이 추가되어 디스크에서는 더 크지만, 하객의 브라우저는 화면에 필요한 크기의 사진과 글자만 담은 폰트를 내려받으므로 전송량은 줄어듭니다. 썸네일이나 폰트를 만들다 실패한 경우에도 같은 방식으로 원본을 넣고 이유를 함께 표시합니다. GitHub Actions 워크플로는 최적화 도구를 설치한 뒤 게시 번들을 만듭니다. 설치에 실패하면 경고를 남기고 최적화하지 않은 번들을 게시합니다.
3. GitHub Pages 게시 소스를 GitHub Actions로 설정합니다. 검토한 `invitation.json`과 사진을 커밋하고, 해당 입력이 포함된 브랜치에서 **Deploy invitation to GitHub Pages**를 수동 실행합니다.
4. 워크플로가 완료되면 게시 주소를 모바일과 데스크톱에서 열어 확정 정보, 사진, 길찾기, 공유와 주소 복사를 확인합니다.
