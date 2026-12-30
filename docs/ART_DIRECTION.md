# 〈심연의 계단〉 아트 방향

목표: **산 에셋·AI 그림이 섞여도 한 게임처럼 보이고, 흔한 에셋 플립으로 보이지 않게.**
핵심은 "무엇을 뽑느냐"보다 **모든 그림을 같은 크기·같은 팔레트·같은 외곽선 규칙으로 통과시키는 것**이다.

## 1. 기본 규칙

| 항목 | 규칙 |
|---|---|
| 캐릭터 크기 | 횡스크롤 48px 높이, 탑다운 32px 높이 |
| 초상화 | **NAI 원본 일러스트 그대로** (대화창 330×440 상반신, 레벨업 전신). 자동 도트 변환은 디테일이 많은 인물에 맞지 않아 쓰지 않는다 |
| 아이콘 | 24×24, 등급 테두리는 코드로 |
| 타일 | 횡스크롤 16px 격자(2배 표시), 탑다운 16px |
| 팔레트 | `tools/pixelate.py`의 고정 44색 — 아래 견본 |
| 외곽선 | 캐릭터·적·아이템만 가장 어두운 색(#0c0a10) 1px. 배경·타일은 외곽선 없음 |
| 포인트 색 | 성화=주황, 저주=보라, 심연=붉은색. 이 셋은 **의미가 있을 때만** 쓴다 |
| 조명 | 왼쪽 위에서. 그림자는 색을 어둡게가 아니라 차가운 쪽(보라·남색)으로 |

![팔레트](art/palette.png)

## 2. 도구별 역할

| 무엇 | 도구 | 이유 |
|---|---|---|
| 캐릭터 초상화·표정 차분·전신 | **NAI** | 애니풍 인물에 강하고 시드 고정으로 표정만 바꾸기 쉽다 |
| 엠블럼·문장·조형물·유물·건물·보스 실루엣 | **Grok** (또는 다른 범용 생성기) | NAI가 약한 사물·상징·구조물 |
| 캐릭터 애니메이션(걷기·공격 프레임) | 도트 전용 AI(PixelLab 등) 또는 외주 | 범용 AI는 프레임마다 모양이 달라진다 |
| 배경·타일 | 유료 팩 + 팔레트 재색칠 | 수량이 많고 격자가 맞아야 한다 |
| 초상화를 뺀 **도트 그림 전부** | `tools/pixelate.py` 로 마무리 | 크기·색·외곽선을 통일 → AI 질감과 출처 티가 사라진다. 작고 단순한 그림(아이콘·엠블럼·소품)일수록 결과가 좋다 |

## 3. 변환 도구 사용법

```bash
# 초상화 (배경 유지)
python3 tools/pixelate.py sera.webp out/sera.png --height 96 --crop 156,0,520,693
# 스프라이트·아이콘·엠블럼 (단색 배경으로 뽑은 뒤 배경 제거 + 외곽선)
python3 tools/pixelate.py emblem.png out/emblem.png --height 24 --cutout
```
- `--crop x,y,w,h` 먼저 자르기 · `--cutout` 단색 배경 제거 · `--no-outline` 외곽선 끄기
- `_x4.png` 확대 미리보기가 같이 저장된다.
- 결과가 지저분하면: 원본을 **더 단순하게** 뽑는 게 변환 옵션 만지는 것보다 효과가 크다.

시험 결과: 인물 초상화는 128px에서도 손으로 찍은 도트 수준이 나오지 않았다 → 초상화는 원본 사용으로 결정.
도트 초상화가 꼭 필요하면 NAI에서 `pixel art, limited palette, flat colors` 로 처음부터 도트풍으로 뽑고 변환기는 격자·팔레트만 맞춘다.

![도트 변환 128px (참고용)](art/pixel_portraits_128.png)

![도트 변환 160px](art/pixel_portraits_160.png)

## 4. 생성 프롬프트 요령

**공통 (도트화가 잘 되는 원본)**
- 단색 배경: NAI `simple background, plain background` / Grok "on a plain flat grey background"
- 큰 덩어리, 적은 디테일: `flat colors, cel shading, bold shapes` · 레이스·자잘한 장신구 줄이기
- 정면 또는 정측면, 잘리지 않게 전신/전체

**Grok — 사물·상징용 예시**
- 교단 문장: "A religious order emblem for a dark fantasy game: a downward staircase inside a broken halo, nine nail marks around it, carved stone, front view, centered, flat lighting, plain grey background, game icon"
- 유물: "Dark fantasy relic item icon, a cracked silver grail with dried black liquid, single object, centered, front view, plain grey background, simple shapes"
- 성화 화로: "Village sacred brazier, iron bowl on stone pedestal with orange flame, three-quarter top-down view, plain background, game asset"

**NAI — 스프라이트 원본용 추가 태그**
- `full body, standing, side view, simple background, flat color, no shadow` + 캐릭터 기존 복장 태그
- 탑다운용은 `from above, full body`

## 5. 주의

- **Steam:** AI로 만든 그래픽을 쓰면 상점 페이지에 공개해야 한다(도트화해도 마찬가지).
- **약관:** NAI·Grok 등 생성 이미지의 상업적 이용 조건은 출시 전에 각 서비스 약관을 직접 확인.
- **산 에셋:** 라이선스가 재색칠·수정을 허용하는지 확인(대부분 허용, 재배포는 금지).
- 한 화면 안에 다른 출처 그림이 나란히 보이면 차이가 드러난다 → 같은 화면에 놓일 것들은 같은 단계로 통과시킨다.
