# 3D 기억관 (3D Memory Museum)

Windows용 3D 전시관 프로그램입니다. Win32 + OpenGL 1.1 고정 파이프라인으로 만들어졌고,
외부 라이브러리 없이 단독 실행됩니다.

- 전시품 6종: 기계식 좌종, 따뜻한 스탠드, 필름 카메라, 버튼 휴대폰, 에나멜 주전자, 데스크톱 컴퓨터
- 전시품을 클릭하면 **한국어 정보 카드**(이름·시대·설명)가 표시됩니다.
- 선택한 전시품으로 카메라가 자동 접근하고, 조명이 집중되며, 전시대에 금색 링이 표시됩니다.
- 빈 곳을 클릭하거나 같은 전시품을 다시 클릭하면 원래 시점으로 돌아갑니다.
- 기본은 **게임형 마우스 시점**입니다. 커서가 숨겨지고 창 중앙에 고정되며, 마우스를 움직이면 시점이 돌아갑니다. 중앙 점 조준선으로 전시품을 선택하고, `M`으로 자유 커서와 전환합니다.

## 실행

ZIP을 풀었다면 `play.bat`을 더블클릭합니다. 64비트 Windows에서는 `museum.exe`,
32비트 Windows에서는 `museum_x86.exe`가 자동 선택됩니다.

| 키 | 기능 |
|----|------|
| 마우스 움직임 | 시점 회전 (게임형, 기본) |
| 마우스 왼쪽 클릭 | 중앙 점 조준선의 전시품 선택 / 정보 카드 + 포커스 |
| M | 마우스 시점 / 자유 커서 전환 |
| 마우스 왼쪽 드래그 | 시점 회전 (M으로 자유 커서를 꺼낸 상태) |
| 마우스 휠 | 줌 |
| W A S D / 방향키 | 이동 |
| E / 왼쪽 Shift | 상승 |
| Q / 왼쪽 Ctrl | 하강 |
| Tab | 빠르게 이동 |
| 1 ~ 6 | 프리셋 시점 (포커스 해제) |
| R / Space | 전시품 회전 정지 / 재개 |
| L / 왼쪽 Alt | 조명 ON / OFF |
| F12 / F | 스크린샷 (`screenshots\photo_XX.png`) |
| ESC | 포커스 해제 → 한 번 더 누르면 종료 |

## 빌드

### Visual Studio

1. Visual Studio 2022에서 `museum.sln`을 엽니다.
2. 구성은 `Release | x64`를 선택합니다.
3. `Ctrl+Shift+B`로 빌드합니다. 결과: `x64\Release\museum.exe`.

### 배치 파일

Visual Studio IDE 없이 x64 + x86을 한 번에 빌드하려면:

```bat
build_release.bat
```

`/MT` 정적 링크라서 대상 PC에 Visual C++ 런타임이 없어도 실행됩니다.

## 구성

```text
museum.cpp              Win32 + OpenGL 소스 (약 2,274줄)
museum.sln / .vcxproj   Visual Studio 2022 프로젝트
models\                 OBJ 모델 24개 (실행 시 로드)
screenshots\            데모 이미지 10장 + 실제 클릭/마우스 테스트 이미지
test_evidence\          테스트 증거 이미지 14장
dist_assets\            배포용 README(중/한)와 미리보기
dist\                   포터블 ZIP (3D_Memory_Museum.zip)
TEST_REPORT.md          기능 검증 및 “남들이 안 열리는” 원인 분석 보고서
```

## 참고

- OpenGL 1.1이 필요합니다. 원격 데스크톱이나 3D 가속이 없는 VM에서는 실행되지 않을 수 있습니다.
- 스크린샷 PNG는 비압축이라 장당 약 4.3 MB입니다. 공유 전 JPG로 변환하는 것을 권장합니다.
- 상세 조작표: `조작키_정리.txt`
- 실행 안내: `실행방법_한국어.txt`
- 검증 보고서: [TEST_REPORT.md](TEST_REPORT.md)
