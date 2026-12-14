"""제5회 K-water AI 경진대회 회고 글의 그림을 다시 만든다.

입력 데이터는 이 파일에 직접 적은 제출 기록(이름·날짜·Public 점수)과
작업 일지에서 옮긴 사고 목록뿐이다. 대회 데이터는 쓰지 않는다.

    python scripts/make_figures.py            # assets/2026-kwater-ai/*.svg
    python scripts/make_figures.py --png      # 같은 그림을 PNG로도

필요: matplotlib. SVG 글자는 텍스트로 남기고(브라우저 글꼴로 렌더),
루트 width/height는 px로 바꿔 둔다(블로그 빌더가 px만 읽는다).
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "assets" / "2026-kwater-ai"

# 색: 범주색은 고정 순서로만 쓴다(검증된 기본 팔레트 1~3번 + 회색).
BLUE = "#257de0"     # 본선 후보 제출 / 에이전트
ORANGE = "#f47230"   # 정보·프로브 제출 / 사람
AQUA = "#00b894"     # 인프라
INK = "#191919"
INK2 = "#666666"
GRID = "#e3e3e3"
SURFACE = "#ffffff"

FONT_STACK = ("system-ui, -apple-system, 'Apple SD Gothic Neo', "
              "'Malgun Gothic', 'Noto Sans KR', sans-serif")

plt.rcParams.update({
    "font.family": ["Apple SD Gothic Neo", "AppleGothic", "Malgun Gothic",
                    "Noto Sans CJK KR", "DejaVu Sans"],
    "font.size": 11,
    "axes.unicode_minus": False,
    "svg.fonttype": "none",
    "axes.edgecolor": INK2,
    "axes.labelcolor": INK,
    "xtick.color": INK2,
    "ytick.color": INK2,
    "figure.facecolor": SURFACE,
    "axes.facecolor": SURFACE,
})

# ---------------------------------------------------------------- 데이터
# (이름, 업로드 완료일, Public 점수, 종류)  종류: cand = 본선 후보, info = 정보·프로브
SUBMISSIONS = [
    ("A", "12/01", 36.78, "cand"),
    ("B", "12/01", 40.80, "cand"),
    ("D3", "12/02", 54.27, "cand"),
    ("P2", "12/03", 60.28, "cand"),
    ("S1", "12/04", 60.34, "cand"),
    ("S3a", "12/04", 60.09, "cand"),
    ("T1", "12/05", 50.90, "info"),
    ("E0", "12/05", 60.28, "info"),
    ("E2", "12/06", 55.23, "info"),
    ("P2T", "12/06", 60.82, "cand"),
    ("P2TR4", "12/07", 55.46, "cand"),
    ("P2T2sA", "12/07", 56.92, "cand"),
    ("P2T2sR0", "12/09", 62.67, "cand"),
    ("P2T5R0", "12/09", 62.53, "cand"),
    ("PE", "12/11", 55.11, "info"),
    ("C2", "12/12", 61.87, "cand"),
    ("R0+A", "12/12", 61.99, "cand"),
    ("D", "12/13", 61.81, "cand"),
    ("E", "12/13", 61.81, "cand"),
]
BASELINE = 42.04   # 운영사 베이스라인 추정(리더보드 동점 다수)
RANK20 = 75.33     # 12/11 집계 20위 (Private 진출선)
RANK1 = 83.22      # 12/11 집계 1위

DAYS = ["12/01", "12/02", "12/03", "12/04", "12/05", "12/06", "12/07",
        "12/08", "12/09", "12/10", "12/11", "12/12", "12/13"]
# 날짜별 잃은 슬롯 수와 이유
LOST = {
    "12/02": (1, "완료 알림 놓침"),
    "12/03": (1, "완료 알림 놓침"),
    "12/08": (2, "포털 로그아웃"),
    "12/10": (2, "낡은 탭 읽음"),
    "12/11": (1, "승인 대기"),
}

# (날짜 인덱스 기준 x, 분류, 한 줄 설명, 바꾼 플로우)
INCIDENTS = [
    (2.0, "지연", "Kaggle 커널 완료 알림 32시간 방치", "예상 종료 시각을 main에 등록"),
    (3.0, "업로드", "세션 재시작에 브라우저가 같이 종료", "브라우저를 세션 밖에서 실행"),
    (6.4, "지연", "대기 루프 알림 놓쳐 GPU 유휴(2회)", "큐 끝에 채움 작업"),
    (7.0, "업로드", "상대경로로 1KB 파일 첨부", "파일명만 받기 + '끊겼' 감시"),
    (7.3, "업로드", "assets.json kind 누락 → E01", "최종 ZIP에 zipcheck 필수"),
    (7.6, "판단", "리더보드 스크레이프 버그 → '60위' 착각", "새 탭 전체 집계로 교체"),
    (10.0, "업로드", "낡은 탭을 읽어 슬롯 2개 유실", "읽기 전 항상 새로고침"),
    (11.0, "사람", "승인 대기로 슬롯 1개 유실", "마감 슬롯은 미리 승인"),
    (11.6, "지연", "DINOv2·SigLIP 재순위 결과 확인 하루 지연", "종료 시각 기반 확인"),
    (12.0, "판단", "LSO 기반 예측 3.5배 과대(PE)", "보정은 hybrid로"),
    (12.3, "업로드", "업로드 중 파일을 제자리 변환", "lsof 확인 + main 신호"),
]
WRITER_SPAN = (2.0, 12.0)   # 12/02 교사 LoRA ~ 12/12 BoN·캡션: 작성기 레버 전부 0


# ---------------------------------------------------------------- 공통
def finish(fig, name: str, png: bool) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    svg = OUT / f"{name}.svg"
    fig.savefig(svg, format="svg", bbox_inches="tight", pad_inches=0.15,
                metadata={"Date": None})
    if png:
        fig.savefig(OUT / f"{name}.png", dpi=160, bbox_inches="tight", pad_inches=0.15)
    plt.close(fig)
    fix_svg(svg)


def fix_svg(path: Path) -> None:
    """pt 단위 루트 크기를 px로, 글꼴 이름에 대체 글꼴을 붙인다."""
    text = path.read_text(encoding="utf-8")

    def to_px(m):
        return f'{m.group(1)}="{round(float(m.group(2)) * 4 / 3)}"'

    head, rest = text.split("<svg", 1)
    tag, body = rest.split(">", 1)
    tag = re.sub(r'\b(width|height)="([0-9.]+)pt"', to_px, tag)
    body = re.sub(r"font-family:[^;\"]*", f"font-family: {FONT_STACK}", body)
    body = re.sub(r"font:\s*([0-9.]+px)\s*'[^']+'",
                  lambda m: f"font: {m.group(1)} {FONT_STACK}", body)
    path.write_text(head + "<svg" + tag + ">" + body, encoding="utf-8")


def box(ax, x, y, w, h, text, color, fill="#ffffff", size=10.5, bold=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.12",
                                linewidth=1.6, edgecolor=color, facecolor=fill))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=size,
            color=INK, fontweight="bold" if bold else "normal", linespacing=1.4)


def arrow(ax, p, q, color=INK2, style="-|>", ls="-", text=None, toff=(0, 0.12)):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle=style, mutation_scale=12,
                                 linewidth=1.3, color=color, linestyle=ls))
    if text:
        mx, my = (p[0] + q[0]) / 2 + toff[0], (p[1] + q[1]) / 2 + toff[1]
        ax.text(mx, my, text, ha="center", va="bottom", fontsize=9, color=INK2)


# ---------------------------------------------------------------- 1. 에이전트 구조
def fig_agents(png: bool) -> None:
    fig, ax = plt.subplots(figsize=(11.5, 7.2))
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 8)
    ax.axis("off")

    # 사람
    box(ax, 4.4, 6.9, 3.2, 0.85, "사용자 (사람)\n가입·로그인·토큰 재발급·제출 승인", ORANGE,
        fill="#fff3ec", bold=True)
    # main
    box(ax, 4.2, 5.25, 3.6, 0.95, "main (team-lead)\n계획·판정 규칙 사전 등록·업로드 실행",
        BLUE, fill="#eef5fd", bold=True)
    arrow(ax, (6.0, 6.9), (6.0, 6.22), color=ORANGE, text="승인", toff=(0.35, -0.12))
    arrow(ax, (5.3, 6.22), (5.3, 6.9), color=BLUE, text="승인 요청·보고", toff=(-0.85, -0.12))

    # 하위 에이전트
    subs = [
        (0.2, "kwater\n분류기 학습·ZIP 빌드\n원격 GPU 큐·검증"),
        (3.1, "kwater-writer\n문장 작성기 실험\n대리 심사"),
        (6.0, "kwater-probe\n리더보드 프로브 설계\n해독표 작성"),
        (8.9, "리서치 에이전트들\n논문·규정·해법 조사\n코드 리뷰"),
    ]
    for x, t in subs:
        box(ax, x, 3.3, 2.75, 1.15, t, BLUE, size=10)
        arrow(ax, (6.0, 5.25), (x + 1.375, 4.47), color=BLUE)
    ax.text(10.4, 4.85, "PROGRESS.md · RESEARCH.md\n(모든 결과는 파일로 남긴다)",
            ha="center", va="center", fontsize=9, color=INK2)

    # 인프라
    infra = [
        (0.2, "가족 공용 Windows GPU PC\nRTX 4060 8GB · GPU 락 · 자원 가드\n공식 런타임 샌드박스"),
        (3.1, "Kaggle 비공개 커널\nT4×2 · 큰 모델 학습\n주 30시간 한도"),
        (6.0, "맥 (조립·업로드는 main)\n원격 브라우저 + puppeteer\n감시 루프"),
        (8.9, "Claude 서브에이전트\n대리 심사(블라인드 패킷)\n학습 사진 설명문"),
    ]
    for x, t in infra:
        box(ax, x, 1.2, 2.75, 1.25, t, AQUA, fill="#ecfaf6", size=9.5)
    arrow(ax, (1.575, 3.3), (1.575, 2.47), color=AQUA)
    arrow(ax, (1.9, 3.3), (4.2, 2.47), color=AQUA)
    arrow(ax, (4.475, 3.3), (4.475, 2.47), color=AQUA)
    arrow(ax, (4.8, 3.3), (10.0, 2.47), color=AQUA)
    arrow(ax, (7.375, 3.3), (7.375, 2.47), color=AQUA)

    # 포털
    box(ax, 6.0, 0.05, 2.75, 0.75, "대회 포털 (하루 2회 제출)", ORANGE, fill="#fff3ec")
    arrow(ax, (7.375, 1.2), (7.375, 0.82), color=ORANGE)

    # 범례
    for i, (c, t) in enumerate([(ORANGE, "사람·외부 경계"), (BLUE, "에이전트"), (AQUA, "실행 환경")]):
        ax.add_patch(FancyBboxPatch((0.25, 0.55 - i * 0.3), 0.25, 0.18, boxstyle="round,pad=0.01",
                                    edgecolor=c, facecolor=c))
        ax.text(0.6, 0.64 - i * 0.3, t, va="center", fontsize=9.5, color=INK)
    ax.set_title("에이전트 구조: 누가 무엇을 하고, 사람은 어디서 개입하나",
                 loc="left", fontsize=14, color=INK, fontweight="bold")
    finish(fig, "agents", png)


# ---------------------------------------------------------------- 2. 점수 타임라인
def fig_scores(png: bool) -> None:
    scored = [(i, s) for i, s in enumerate(SUBMISSIONS) if s[2] is not None]
    fig, ax = plt.subplots(figsize=(11.5, 5.6))
    for kind, color, label in [("cand", BLUE, "본선 후보 제출"), ("info", ORANGE, "정보·프로브 제출")]:
        xs = [i for i, s in scored if s[3] == kind]
        ys = [s[2] for i, s in scored if s[3] == kind]
        ax.scatter(xs, ys, s=60, color=color, edgecolor=SURFACE, linewidth=2, zorder=3, label=label)
    # 최고점 추이(계단)
    best, bx, by = 0.0, [], []
    for i, s in scored:
        best = max(best, s[2])
        bx.append(i)
        by.append(best)
    ax.step(bx, by, where="post", color=BLUE, linewidth=2, alpha=0.45, zorder=2, label="그때까지 최고점")

    for i, s in scored:
        dy = -13 if s[0] in ("S3a", "P2T5R0", "C2") else 8
        ax.annotate(f"{s[0]}\n{s[2]:.2f}" if s[0] in ("P2T2sR0",) else s[0], (i, s[2]),
                    textcoords="offset points", xytext=(0, dy), ha="center",
                    va="bottom" if dy > 0 else "top", fontsize=9, color=INK)
    pending = [i for i, s in enumerate(SUBMISSIONS) if s[2] is None]
    if pending:
        ax.text(sum(pending) / len(pending), 37, "D · E\n마감 뒤 채점\n(점수 미기록)",
                ha="center", va="center", fontsize=8.5, color=INK2)

    for y, t in [(RANK1, f"1위 {RANK1}"), (RANK20, f"20위 {RANK20} (Private 진출선)"),
                 (BASELINE, f"베이스라인 추정 {BASELINE}")]:
        ax.axhline(y, color=INK2, linewidth=1, linestyle=(0, (4, 3)), zorder=1)
        ax.text(len(SUBMISSIONS) - 0.6, y + 0.5, t, ha="right", va="bottom", fontsize=9, color=INK2)

    ax.set_xticks(range(len(SUBMISSIONS)))
    ax.set_xticklabels([s[1] for s in SUBMISSIONS], fontsize=8.5, rotation=0)
    ax.set_xlim(-0.6, len(SUBMISSIONS) - 0.4)
    ax.set_ylim(34, 86)
    ax.set_ylabel("Public 점수 (100점)")
    ax.set_xlabel("업로드 완료일 (제출 순서)")
    ax.grid(axis="y", color=GRID, linewidth=1)
    ax.set_axisbelow(True)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    ax.legend(loc="upper left", bbox_to_anchor=(0.0, 0.86), frameon=False, fontsize=9.5)
    ax.set_title("제출 19회의 Public 점수. 최고 62.67에서 멈췄고 20위선과 12.7점 차",
                 loc="left", fontsize=14, color=INK, fontweight="bold")
    finish(fig, "scores", png)


# ---------------------------------------------------------------- 3. 하루 흐름 시퀀스
def fig_loop(png: bool) -> None:
    lanes = ["사용자", "main", "kwater / writer", "원격 GPU·Kaggle", "업로드 스크립트", "대회 포털"]
    colors = [ORANGE, BLUE, BLUE, AQUA, AQUA, ORANGE]
    fig, ax = plt.subplots(figsize=(11.5, 8.2))
    n = len(lanes)
    xs = [0.9 + i * 2.0 for i in range(n)]
    top, bottom = 10.6, 0.3
    ax.set_xlim(0, xs[-1] + 1.0)
    ax.set_ylim(bottom - 0.2, top + 0.9)
    ax.axis("off")
    for x, t, c in zip(xs, lanes, colors):
        box(ax, x - 0.85, top, 1.7, 0.6, t, c, size=10, bold=True)
        ax.plot([x, x], [bottom, top], color=GRID, linewidth=1.5, zorder=0)

    L = dict(zip(["U", "M", "K", "G", "S", "P"], xs))
    steps = [
        ("K", "G", "후보 학습·OOF 예측 (예상 종료 시각을 main에 등록)"),
        ("G", "K", "가중치·검증 결과"),
        ("K", "K", "ZIP 조립 → zipcheck → 공식 이미지 샌드박스"),
        ("K", "M", "후보 + 예측 점수 + 해독 규칙(사전 등록)"),
        ("M", "U", "오늘 슬롯에 낼 후보 승인 요청"),
        ("U", "M", "승인"),
        ("M", "S", "업로드 시작 (파일명만 전달)"),
        ("S", "P", "13.5GB 업로드 ≈ 21분"),
        ("S", "S", "감시 루프: 새로고침 → 진행률·'끊겼'·E0x 문구 확인"),
        ("P", "S", "채점 완료 (수 시간 뒤)"),
        ("S", "M", "점수"),
        ("M", "K", "사전 등록 규칙으로 해독 → 다음 후보 결정"),
    ]
    y = top - 0.55
    dy = (top - bottom - 0.8) / len(steps)
    for a, b, t in steps:
        xa, xb = L[a], L[b]
        if a == b:
            ax.add_patch(FancyArrowPatch((xa, y + 0.12), (xa, y - 0.32), connectionstyle="arc3,rad=-1.2",
                                         arrowstyle="-|>", mutation_scale=11, color=INK2, linewidth=1.2))
            ax.text(xa + 0.45, y - 0.08, t, va="center", fontsize=9.3, color=INK)
        else:
            ax.add_patch(FancyArrowPatch((xa, y), (xb, y), arrowstyle="-|>", mutation_scale=12,
                                         color=INK2, linewidth=1.3))
            ax.text((xa + xb) / 2, y + 0.07, t, ha="center", va="bottom", fontsize=9.3, color=INK)
        y -= dy
    ax.set_title("하루 흐름: 학습 → 검증 → 승인 → 업로드 → 채점 대기 → 해독",
                 loc="left", fontsize=14, color=INK, fontweight="bold")
    finish(fig, "daily-loop", png)


# ---------------------------------------------------------------- 4. 사고 타임라인 + 슬롯
def fig_incidents(png: bool) -> None:
    cats = ["업로드", "지연", "판단", "사람"]
    cat_color = {"업로드": ORANGE, "지연": BLUE, "판단": "#6a4ce2", "사람": AQUA}
    fig, (ax, ax2) = plt.subplots(2, 1, figsize=(12, 8.6), height_ratios=[4.2, 1],
                                  sharex=True, gridspec_kw={"hspace": 0.08})
    rows = list(range(len(INCIDENTS)))
    for r, (x, cat, desc, fix) in zip(rows, INCIDENTS):
        yy = len(INCIDENTS) - r
        ax.scatter([x], [yy], s=70, color=cat_color[cat], edgecolor=SURFACE, linewidth=2, zorder=3)
        tx = x + 0.15 if x < 7 else x - 0.15
        ha = "left" if x < 7 else "right"
        ax.text(tx, yy + 0.05, desc, ha=ha, va="bottom", fontsize=9.6, color=INK)
        ax.text(tx, yy - 0.05, "→ " + fix, ha=ha, va="top", fontsize=8.8, color=INK2)
    # 작성기 레버 구간
    yw = 0.0
    ax.plot(WRITER_SPAN, [yw, yw], color="#6a4ce2", linewidth=6, solid_capstyle="round", alpha=0.35)
    ax.text(sum(WRITER_SPAN) / 2, yw + 0.25,
            "문장 작성기 레버 (교사 LoRA · RAG · 8B · 고해상도 · BoN · 캡션): 리더보드 이득 전부 0",
            ha="center", va="bottom", fontsize=9.6, color=INK)
    ax.set_ylim(-0.8, len(INCIDENTS) + 1.0)
    ax.set_yticks([])
    for sp in ("top", "right", "left"):
        ax.spines[sp].set_visible(False)
    for c in cats:
        ax.scatter([], [], s=60, color=cat_color[c], label={"업로드": "업로드·빌드", "지연": "알림·확인 지연",
                                                             "판단": "판단 오류", "사람": "사람 개입 경계"}[c])
    ax.legend(loc="upper left", ncol=4, frameon=False, fontsize=9.5, bbox_to_anchor=(0, 1.02))
    ax.set_title("사고와 교훈: 무엇이 틀렸고 플로우를 어떻게 바꿨나",
                 loc="left", fontsize=14, color=INK, fontweight="bold", pad=22)

    # 슬롯 막대: 사용 / 유실
    used = {}
    for s in SUBMISSIONS:
        used[s[1]] = used.get(s[1], 0) + 1
    xs = list(range(len(DAYS)))
    u = [used.get(d, 0) for d in DAYS]
    lost = [LOST.get(d, (0, ""))[0] for d in DAYS]
    ax2.bar(xs, u, width=0.6, color=BLUE, label="사용한 슬롯")
    lx = [x for x, v in zip(xs, lost) if v]
    ax2.bar(lx, [lost[x] for x in lx], width=0.6, bottom=[u[x] for x in lx], color="#ffffff",
            edgecolor=ORANGE, hatch="///", linewidth=1.2, label="잃은 슬롯")
    ax2.set_ylim(0, 3.0)
    ax2.set_yticks([0, 1, 2])
    ax2.set_ylabel("하루 2회")
    ax2.set_xticks(xs)
    ax2.set_xticklabels(DAYS, fontsize=9)
    for sp in ("top", "right"):
        ax2.spines[sp].set_visible(False)
    ax2.legend(loc="upper left", ncol=2, frameon=False, fontsize=9)
    ax.tick_params(axis="x", length=0)
    ax2.text(len(DAYS) - 0.5, 2.55, f"사용 {sum(u)} · 유실 {sum(lost)} / 전체 {2 * len(DAYS)}",
             ha="right", fontsize=9, color=INK2)
    ax.set_xlim(-0.5, len(DAYS) - 0.5)
    finish(fig, "incidents", png)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--png", action="store_true", help="PNG도 함께 저장")
    args = ap.parse_args()
    fig_agents(args.png)
    fig_scores(args.png)
    fig_loop(args.png)
    fig_incidents(args.png)
    print("saved to", OUT)


if __name__ == "__main__":
    main()
