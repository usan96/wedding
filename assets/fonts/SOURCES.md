# 폰트 출처와 변환 방법

청첩장에서 쓰는 웹 폰트의 원본 위치와 WOFF2 파일을 만든 명령을 기록합니다. 폰트를 다시 만들거나 새 버전으로 바꿀 때 이 순서를 따라 주세요. 이 문서는 게시 번들에 포함되지 않습니다.

원본 파일은 모두 [Google Fonts 저장소](https://github.com/google/fonts)에서 받습니다. 변환은 저장소 밖의 임시 폴더에서 진행하고, 완성된 파일만 이 폴더로 복사합니다. 명령은 [uv](https://docs.astral.sh/uv/)로 fontTools와 brotli를 임시로 설치해 실행합니다.

## 라이선스

| 파일 | 서체 | 라이선스 |
| --- | --- | --- |
| `gowun-dodum.woff2` | Gowun Dodum | SIL Open Font License 1.1 — `gowun-dodum-OFL.txt` |
| `gowun-batang.woff2` | Gowun Batang | SIL Open Font License 1.1 — `gowun-batang-OFL.txt` |
| `cormorant-garamond-500.woff2`, `cormorant-garamond-500-italic.woff2` | Cormorant Garamond | SIL Open Font License 1.1 — `cormorant-garamond-OFL.txt` |

폰트 파일을 옮기거나 게시할 때는 라이선스 문서를 함께 둡니다.

## 원본 받기

```sh
mkdir -p /tmp/wedding-work/fonts/src /tmp/wedding-work/fonts/out
cd /tmp/wedding-work/fonts/src
curl -fsSL -o GowunBatang-Regular.ttf https://raw.githubusercontent.com/google/fonts/main/ofl/gowunbatang/GowunBatang-Regular.ttf
curl -fsSL -o gowunbatang-OFL.txt https://raw.githubusercontent.com/google/fonts/main/ofl/gowunbatang/OFL.txt
curl -fsSL -o 'CormorantGaramond[wght].ttf' 'https://raw.githubusercontent.com/google/fonts/main/ofl/cormorantgaramond/CormorantGaramond%5Bwght%5D.ttf'
curl -fsSL -o 'CormorantGaramond-Italic[wght].ttf' 'https://raw.githubusercontent.com/google/fonts/main/ofl/cormorantgaramond/CormorantGaramond-Italic%5Bwght%5D.ttf'
curl -fsSL -o cormorantgaramond-OFL.txt https://raw.githubusercontent.com/google/fonts/main/ofl/cormorantgaramond/OFL.txt
```

URL 안의 대괄호는 `%5B`, `%5D`로 적습니다. zsh에서는 대괄호가 들어간 파일 이름을 따옴표로 감싸야 합니다.

## Gowun Batang

원본: https://raw.githubusercontent.com/google/fonts/main/ofl/gowunbatang/GowunBatang-Regular.ttf

한글 본문용 서체라 글자를 덜어내지 않고 전체를 WOFF2로 변환합니다. 게시 번들을 만들 때 생성기가 페이지에 쓰인 글자만 남깁니다.

```sh
cd /tmp/wedding-work/fonts/out
uv run --no-project --with fonttools --with brotli fonttools ttLib.woff2 compress -o gowun-batang.woff2 /tmp/wedding-work/fonts/src/GowunBatang-Regular.ttf
```

라이선스: https://raw.githubusercontent.com/google/fonts/main/ofl/gowunbatang/OFL.txt 를 `gowun-batang-OFL.txt`로 저장합니다.

## Cormorant Garamond 500

원본:
- 정체: https://raw.githubusercontent.com/google/fonts/main/ofl/cormorantgaramond/CormorantGaramond%5Bwght%5D.ttf
- 이탤릭: https://raw.githubusercontent.com/google/fonts/main/ofl/cormorantgaramond/CormorantGaramond-Italic%5Bwght%5D.ttf

가변 폰트에서 굵기 500만 고정한 뒤, 영문·숫자·라틴 기호와 문장 부호만 남겨 WOFF2로 저장합니다.

```sh
cd /tmp/wedding-work/fonts/out
uv run --no-project --with fonttools --with brotli fonttools varLib.instancer '/tmp/wedding-work/fonts/src/CormorantGaramond[wght].ttf' wght=500 -o cormorant-garamond-500.ttf
uv run --no-project --with fonttools --with brotli fonttools varLib.instancer '/tmp/wedding-work/fonts/src/CormorantGaramond-Italic[wght].ttf' wght=500 -o cormorant-garamond-500-italic.ttf
uv run --no-project --with fonttools --with brotli pyftsubset cormorant-garamond-500.ttf --unicodes=U+0020-007E,U+00A0-00FF,U+2010-2027,U+2030-203A --layout-features='*' --flavor=woff2 --output-file=cormorant-garamond-500.woff2
uv run --no-project --with fonttools --with brotli pyftsubset cormorant-garamond-500-italic.ttf --unicodes=U+0020-007E,U+00A0-00FF,U+2010-2027,U+2030-203A --layout-features='*' --flavor=woff2 --output-file=cormorant-garamond-500-italic.woff2
```

라이선스: https://raw.githubusercontent.com/google/fonts/main/ofl/cormorantgaramond/OFL.txt 를 `cormorant-garamond-OFL.txt`로 저장합니다.

## 이 폴더에 넣기

```sh
cp /tmp/wedding-work/fonts/out/gowun-batang.woff2 /tmp/wedding-work/fonts/out/cormorant-garamond-500.woff2 /tmp/wedding-work/fonts/out/cormorant-garamond-500-italic.woff2 assets/fonts/
cp /tmp/wedding-work/fonts/src/gowunbatang-OFL.txt assets/fonts/gowun-batang-OFL.txt
cp /tmp/wedding-work/fonts/src/cormorantgaramond-OFL.txt assets/fonts/cormorant-garamond-OFL.txt
```

이 명령은 저장소 루트에서 실행합니다. 새 폰트 파일을 추가했다면 `scripts/generate_invitation.py`의 `INVITATION_FONTS`와 `styles.css`의 `@font-face`에도 등록해 주세요.
