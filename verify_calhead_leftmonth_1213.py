#!/usr/bin/env python3
"""달력 상단 헤더: 좌측 월 · 우측 수입/지출 세로 정렬(박스 제거) 검증 (2026-12-13 밤).

  LEDGER_API_TOKEN=... python3 verify_calhead_leftmonth_1213.py local
  LEDGER_API_TOKEN=... python3 verify_calhead_leftmonth_1213.py live

확인 항목
  · 헤더가 한 줄: 좌측 ‹ 12월 2026 › (좌측 정렬·왼쪽 여백 12px) / 우측 수입·지출·일반·정기 3줄(오른쪽 끝 정렬)
  · 요약 박스 제거: 배경 transparent · 그림자 none · 테두리 0 · ::before(세로선) 없음
  · 글자 크기·굵기·색 유지: 금액 clamp(16,5vw,20)/400, 라벨 11px(≤370 10px)/600, 일반·정기 clamp(9,2.7vw,10.5)
  · 오른쪽 정렬: 세 줄의 오른쪽 끝이 같은 x(±0.5px), 좌측 월 그룹과 겹침 없음
  · 하단 [월간|주간] · 12월 전체 줄 유지, 헤더 아래로 밀림 없음
  · 가로 넘침 0 · 글자 잘림 0 · 줄 겹침 0 · 콘솔 오류 0 (390·320, 12월·11월, 월간·주간, 8자리 극단값)
"""
import functools
import http.server
import json
import os
import pathlib
import socketserver
import sys
import threading

from playwright.sync_api import sync_playwright

TOKEN = os.environ.get("LEDGER_API_TOKEN", "")
ROOT = pathlib.Path("/workspace/work/ledger-pages")
DL = pathlib.Path("/workspace/downloads")
MODE = sys.argv[1] if len(sys.argv) > 1 else "local"
PORT = 8902


def serve():
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", PORT),
                                   functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(ROOT)))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


READ = r"""() => {
  const q = s => document.querySelector('#screen-calendar ' + s);
  const R = el => el ? el.getBoundingClientRect() : null;
  const cs = el => el ? getComputedStyle(el) : null;
  const txt = el => (el && typeof el.innerText === 'string') ? el.innerText.replace(/\s+/g, ' ').trim() : null;
  const box = el => { const r = R(el); return r ? {t: +r.top.toFixed(2), b: +r.bottom.toFixed(2), h: +r.height.toFixed(2),
      l: +r.left.toFixed(2), r: +r.right.toFixed(2), w: +r.width.toFixed(2)} : null; };
  const bar = q('.calbar'), ml = q('.calml'), money = q('.calmoney');
  const cmls = [...document.querySelectorAll('#screen-calendar .calmoney > .cml')];
  const reg = q('.calmoney > .calreg');
  const iC = cmls[0], eC = cmls[1];
  const iA = iC.querySelector('.mv'), eA = eC.querySelector('.mv');
  const iL = iC.querySelector('.mk'), eL = eC.querySelector('.mk');
  const mc = cs(money), bc = cs(money, '::before'), barC = cs(bar);
  const ylabel = q('.calym b');
  const clipped = [];
  ['.calmoney .cml', '.calmoney .mv', '.calmoney .mk', '.calmoney .calreg', '.calym', '.calreg']
    .forEach(sel => document.querySelectorAll('#screen-calendar ' + sel).forEach(el => {
      if (el.scrollWidth > el.clientWidth + 1) clipped.push(sel + ':' + txt(el));
    }));
  return {
    month: state.month, calMode: state.calMode, vw: innerWidth,
    scrollW: document.documentElement.scrollWidth,
    top: box(q('.cal-top')), bar: box(bar), ml: box(ml), money: box(money),
    cml: {inc: box(iC), exp: box(eC), reg: box(reg)},
    sub: {seg: box(q('.calseg')), when: box(q('.calwhen')), row: box(q('.calsub'))},
    texts: {ym: txt(q('.calym')), ymB: txt(ylabel), inc: txt(iC), exp: txt(eC), reg: txt(reg),
            when: txt(q('.calwhen'))},
    styles: {
      moneyBg: mc.backgroundColor, moneyShadow: mc.boxShadow, moneyBorder: mc.borderTopWidth,
      moneyRadius: mc.borderRadius, moneyDisplay: mc.display, moneyDir: mc.flexDirection,
      beforeContent: bc.content, beforeW: bc.width, beforeBg: bc.backgroundColor,
      barDisplay: barC.display, barJustify: barC.justifyContent,
      mvFs: cs(iA).fontSize, mvFw: cs(iA).fontWeight, mvLh: cs(iA).lineHeight,
      incColor: cs(iA).color, expColor: cs(eA).color,
      mkFs: cs(iL).fontSize, mkFw: cs(iL).fontWeight,
      regFs: cs(reg).fontSize, regFw: cs(reg).fontWeight,
      regAlign: cs(reg).textAlign, regWhite: cs(reg).whiteSpace
    },
    rightEdges: {inc: +R(iA).right.toFixed(2), exp: +R(eA).right.toFixed(2), reg: +R(reg).right.toFixed(2),
                 money: +R(money).right.toFixed(2), bar: +R(bar).right.toFixed(2)},
    gaps: {mlToMoney: +(R(money).left - R(ml).right).toFixed(2),
           incToExp: +(R(eC).top - R(iC).bottom).toFixed(2),
           expToReg: +(R(reg).top - R(eC).bottom).toFixed(2),
           barToSub: +(R(q('.calsub')).top - R(bar).bottom).toFixed(2)},
    clipped
  };
}"""


def check(tag, d, errs):
    def bad(m):
        errs.append(tag + ": " + m)

    s = d["styles"]
    # 1) 박스 제거
    if s["moneyBg"] != "rgba(0, 0, 0, 0)":
        bad("요약 박스 배경이 남음 %s" % s["moneyBg"])
    if s["moneyShadow"] != "none":
        bad("요약 박스 그림자가 남음 %s" % s["moneyShadow"])
    if s["moneyBorder"] != "0px":
        bad("요약 박스 테두리가 남음 %s" % s["moneyBorder"])
    if s["beforeContent"] not in ("none", "normal"):
        bad("세로 구분선(::before)이 남음 content=%s w=%s" % (s["beforeContent"], s["beforeW"]))
    # 2) 한 줄 배치: 좌측 월 좌측 정렬 · 우측 금액 오른쪽 정렬
    if s["barDisplay"] != "flex" or s["barJustify"] != "space-between":
        bad("헤더 배치 %s/%s" % (s["barDisplay"], s["barJustify"]))
    if s["moneyDisplay"] != "flex" or s["moneyDir"] != "column":
        bad("수입·지출 세로 정렬 아님 %s/%s" % (s["moneyDisplay"], s["moneyDir"]))
    if abs(d["ml"]["l"] - 12) > 0.6:
        bad("월 그룹이 왼쪽 끝에 붙지 않음 l=%.2f" % d["ml"]["l"])
    if d["ml"]["l"] >= d["money"]["l"]:
        bad("월 그룹이 금액보다 오른쪽")
    if d["gaps"]["mlToMoney"] < 4:
        bad("월과 금액이 붙음(간격 %.2f)" % d["gaps"]["mlToMoney"])
    re_ = d["rightEdges"]
    for k in ("inc", "exp", "reg"):
        if abs(re_[k] - re_["money"]) > 0.6:
            bad("%s 오른쪽 끝 어긋남 %.2f vs %.2f" % (k, re_[k], re_["money"]))
    if abs(re_["money"] - re_["bar"]) > 0.6:
        bad("금액 블록이 헤더 오른쪽 끝에 붙지 않음 %.2f vs %.2f" % (re_["money"], re_["bar"]))
    # 3) 세 줄이 위에서 아래로, 겹침 없음
    if d["gaps"]["incToExp"] < 0:
        bad("수입·지출 줄 겹침 %.2f" % d["gaps"]["incToExp"])
    if d["gaps"]["expToReg"] < 0:
        bad("지출·일반정기 줄 겹침 %.2f" % d["gaps"]["expToReg"])
    if d["gaps"]["barToSub"] < 0:
        bad("헤더와 [월간|주간] 줄 겹침 %.2f" % d["gaps"]["barToSub"])
    # 4) 글자 크기·굵기·색 유지
    want_mv = {"390": "19.5px", "320": "15.5px"}.get(str(d["vw"]))
    if want_mv and s["mvFs"] != want_mv:
        bad("금액 글자 크기 %s (기대 %s)" % (s["mvFs"], want_mv))
    if s["mvFw"] != "400":
        bad("금액 굵기 %s (기대 400)" % s["mvFw"])
    if s["incColor"] != "rgb(74, 130, 196)":
        bad("수입 색 %s" % s["incColor"])
    if s["expColor"] != "rgb(214, 104, 104)":
        bad("지출 색 %s" % s["expColor"])
    want_mk = "11px" if d["vw"] > 370 else "10px"
    if s["mkFs"] != want_mk or s["mkFw"] != "600":
        bad("라벨 %s/%s (기대 %s/600)" % (s["mkFs"], s["mkFw"], want_mk))
    if s["regFw"] != "500" or s["regAlign"] != "right":
        bad("일반·정기 줄 %s/%s (기대 500/right)" % (s["regFw"], s["regAlign"]))
    # 5) 넘침·잘림
    if d["scrollW"] > d["vw"] + 1:
        bad("문서 가로 넘침 %s>%s" % (d["scrollW"], d["vw"]))
    if d["clipped"]:
        bad("글자 잘림 " + str(d["clipped"][:6]))
    for key, b in (("inc", d["cml"]["inc"]), ("exp", d["cml"]["exp"]), ("reg", d["cml"]["reg"])):
        if b and b["r"] > d["vw"] + 0.6:
            bad("%s 이 화면 오른쪽을 넘음 %.2f" % (key, b["r"]))
    # 6) 하단 컨트롤 유지
    if not d["sub"]["seg"] or not d["sub"]["when"]:
        bad("하단 [월간|주간]·전체 표시가 사라짐")


def main():
    serve()
    errors, fcheck, out = [], [], {"mode": MODE}
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--lang=ko-KR"])
        ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=3,
                            is_mobile=True, has_touch=True, locale="ko-KR", timezone_id="Asia/Seoul",
                            user_agent=("Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) "
                                        "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1"))
        pg = ctx.new_page()
        pg.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))
        pg.on("console", lambda m: errors.append("console: " + m.text) if m.type == "error" else None)
        url = ("http://127.0.0.1:%d/index.html" % PORT if MODE != "live"
               else "https://byuliyagi.github.io/family-ledger-test/") + "#token=" + TOKEN
        pg.goto(url, wait_until="load", timeout=90000)
        pg.wait_for_function("() => (state.tx || []).length > 0", timeout=60000)
        pg.wait_for_timeout(1600)

        def read(tag, shot=None, shothead=None):
            d = pg.evaluate(READ)
            out[tag] = d
            check(tag, d, fcheck)
            if shot:
                pg.screenshot(path=str(DL / shot))
            if shothead:
                pg.locator("#screen-calendar .cal-top").screenshot(path=str(DL / shothead))
            return d

        def month(m, mode="month", week=2):
            pg.evaluate("(a) => { state.month=a.m; state.calMode=a.mode; state.weekIdx=a.week; state.calDate=''; renderCalendar(); }",
                        {"m": m, "mode": mode, "week": week})
            pg.wait_for_timeout(900)

        month("2026-12")
        read("dec390", "ledger_cal_head_leftmonth.png", "_headleft_dec_390.png")
        month("2026-11")
        read("nov390", None, "_headleft_nov_390.png")
        month("2026-12", "week", 2)
        read("decWeek390", None, "_headleft_decweek_390.png")

        # 글꼴 대체(아이폰 시스템 글꼴) 시뮬레이션
        pg.evaluate("""() => { const s = document.createElement('style'); s.id = '__fontsim';
          s.textContent = '#screen-calendar .cal-top, #screen-calendar .cal-top *{font-family:"Noto Sans CJK KR","Noto Sans KR",sans-serif !important;}';
          document.head.appendChild(s); }""")
        month("2026-12")
        out["fontSim390"] = pg.evaluate(READ)
        check("fontSim390", out["fontSim390"], fcheck)
        pg.locator("#screen-calendar .cal-top").screenshot(path=str(DL / "_headleft_fontsim_390.png"))
        pg.evaluate("() => { const e = document.getElementById('__fontsim'); if (e) e.remove(); }")

        # 8자리 극단 금액
        month("2026-12")
        pg.evaluate("""() => {
          const box = document.querySelector('#screen-calendar .calmoney');
          const cmls = box.querySelectorAll('.cml');
          cmls[0].querySelector('.mv').textContent = '12,345,678원';
          cmls[1].querySelector('.mv').textContent = '98,765,432원';
          box.querySelector('.calreg').innerHTML = '일반 <span class="rg">98,765,432</span> · 정기 <span class="rg">1,111,111</span>';
        }""")
        pg.wait_for_timeout(400)
        d = pg.evaluate(READ)
        out["extreme390"] = {k: d[k] for k in ("rightEdges", "gaps", "clipped", "scrollW", "vw", "cml")}
        check("extreme390", d, fcheck)
        pg.locator("#screen-calendar .cal-top").screenshot(path=str(DL / "_headleft_extreme_390.png"))

        pg.set_viewport_size({"width": 320, "height": 844})
        pg.wait_for_timeout(800)
        month("2026-12")
        read("dec320", None, "_headleft_dec_320.png")
        month("2026-11")
        read("nov320", None, "_headleft_nov_320.png")
        month("2026-12", "week", 2)
        read("decWeek320", None, "_headleft_decweek_320.png")
        month("2026-12")
        pg.evaluate("""() => {
          const box = document.querySelector('#screen-calendar .calmoney');
          const cmls = box.querySelectorAll('.cml');
          cmls[0].querySelector('.mv').textContent = '12,345,678원';
          cmls[1].querySelector('.mv').textContent = '98,765,432원';
          box.querySelector('.calreg').innerHTML = '일반 <span class="rg">98,765,432</span> · 정기 <span class="rg">1,111,111</span>';
        }""")
        pg.wait_for_timeout(400)
        d = pg.evaluate(READ)
        out["extreme320"] = {k: d[k] for k in ("rightEdges", "gaps", "clipped", "scrollW", "vw", "cml")}
        check("extreme320", d, fcheck)
        pg.locator("#screen-calendar .cal-top").screenshot(path=str(DL / "_headleft_extreme_320.png"))

        # 동작 회귀: 월 이동·주간 전환·달 선택 시트
        pg.reload(wait_until="load")
        pg.wait_for_function("() => (state.tx || []).length > 0", timeout=60000)
        pg.evaluate("() => { state.month='2026-12'; state.calMode='month'; renderCalendar(); }")
        pg.wait_for_timeout(800)
        pg.click("#screen-calendar .calseg button[data-cmode='week']")
        pg.wait_for_timeout(700)
        out["afterWeekTap"] = pg.evaluate("() => ({mode: state.calMode, chips: document.querySelectorAll('#screen-calendar .wcell .dchip').length})")
        pg.click("#screen-calendar .calseg button[data-cmode='month']")
        pg.wait_for_timeout(700)
        pg.click("#screen-calendar .calnav[data-cnav='-1']")
        pg.wait_for_timeout(900)
        out["afterPrev"] = pg.evaluate("() => ({month: state.month, head: document.querySelector('#screen-calendar .calym').innerText.replace(/\\s+/g,' ')})")
        pg.click("#screen-calendar .calnav[data-cnav='1']")
        pg.wait_for_timeout(900)
        out["afterNext"] = pg.evaluate("() => ({month: state.month, head: document.querySelector('#screen-calendar .calym').innerText.replace(/\\s+/g,' ')})")
        pg.click("#screen-calendar .calym")
        pg.wait_for_timeout(800)
        out["monthSheet"] = pg.evaluate("() => { const p = document.getElementById('sheetPanel'); const r = p ? p.getBoundingClientRect() : null;"
                                     " return {has: !!p, h: r ? +r.height.toFixed(1) : 0, items: p ? p.querySelectorAll('[data-m]').length : 0,"
                                     " text: p ? (p.innerText||'').slice(0, 30) : ''}; }")
        pg.screenshot(path=str(DL / "_headleft_after_taps.png"))

        out["errors"] = errors
        out["failedChecks"] = fcheck
        b.close()
    print(json.dumps(out, ensure_ascii=False, indent=1))
    if fcheck or errors:
        sys.exit(1)


if __name__ == "__main__":
    main()
