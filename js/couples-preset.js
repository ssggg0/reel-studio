/* REEL STUDIO — 참외가 만든 '커플 UNO' 편집본 프리셋 (2026-11-29)
   · 대본 32큐: work/couples/build/cues_v2.json (start/end 그대로 · [[..]] 키워드 마크업 유지)
   · 효과음 4곳: work/couples/build/sfx_applied.json (2.05 휙 / 33.30 틀렸어 / 55.62 딸깍 / 57.90 슬픈 바이올린)
   · 영상: originals/couples_uno_clean_60s.mp4 — 무자막·무워터마크 클린 컷 + 대사만(효과음 뺀) 오디오, 60.47초
   · 제목: cues_v2.json titles 4안 (2안이 v2 기본) */
(function () {
  window.RS = window.RS || {};
  var TONE = { want: '#FFD400', gasp: '#FF5F72', calm: '#4FE3C1' };
  RS.couplesPreset = {
    key: 'couples_uno',
    label: '커플 UNO 쇼츠 v2',
    badge: '🎬',
    note: '32큐 · 효과음 4곳 · 클린 60.5초',
    desc: '이기고 있던 사람이 마지막에 무너지는 UNO 게임 — 자막 32큐와 효과음 4곳이 그대로 들어 있습니다.',
    video: { url: 'originals/couples_uno_clean_60s.mp4', name: 'couples_uno_clean_60s.mp4', len: 60.47, w: 720, h: 1280 },
    tail: 1.3, /* 마지막 큐(59.17s) 뒤 영상·바이올린 여운 */
    style: {
      id: 'couples-uno-v2', name: '🎬 커플 UNO v2', builtin: true, ratio: '9:16', sample: 'docu',
      short: '흰 라운드 제목 · 다크 자막 박스',
      desc: '커플 UNO v2 확정 스타일 — 흰 라운드 제목 카드(검정 글씨) + 다크 라운드 자막 박스 + 톤별 키워드 컬러',
      hook: { on: true, style: 'card', color: '#111114', accent: '#FF5F72', bg: '#FFFFFF', size: 54, font: '"Apple SD Gothic Neo","Malgun Gothic","Noto Sans KR",sans-serif', band: 0.064, lh: 1.26 },
      sub: { fontSize: 76, weight: 900, accent: '#FFD400', box: true, boxColor: 'rgba(9,10,14,.94)', radius: 20, pos: 0.572, font: '"Apple SD Gothic Neo","Malgun Gothic","Noto Sans KR",sans-serif', stroke: 0, autoNumber: false },
      card: { on: false, style: 'square', bg: 'rgba(0,0,0,.9)', radius: 0, name: '시청자', handle: '@viewer', x: 0.07, y: 0.40 },
      tag: { on: false, text: '' },
      grade: 'none', bright: 0, contrast: 0, sat: 0, zoom: 1.0, offset: 0.5, letterbox: 0,
      bgm: { id: '', volume: 0, duck: 0.5 }, voiceRate: 1.0
    },
    cues: [
      { index: 1, start: 0.0, end: 1.3, text: "[[9]]만 나오면 이기는 거임", tone: "want", accent: "#FFD400" },
      { index: 2, start: 1.333, end: 2.3, text: "[[9]]!! [[9]] 좀!!", tone: "want", accent: "#FFD400", sfx: "p001", sfxVol: 16, sfxAt: 2.05 },
      { index: 3, start: 2.333, end: 3.133, text: "[[9]]!! [[9]]!! [[9]]!!", tone: "want", accent: "#FFD400" },
      { index: 4, start: 3.2, end: 4.1, text: "제발 [[9]] 한 장만", tone: "want", accent: "#FFD400" },
      { index: 5, start: 4.6, end: 5.4, text: "또 [[9]]가 아니잖아;;", tone: "gasp", accent: "#FF5F72" },
      { index: 6, start: 5.867, end: 7.333, text: "아 [[망했어]] 망했어", tone: "gasp", accent: "#FF5F72" },
      { index: 7, start: 7.4, end: 8.567, text: "난 괜찮아, [[여유]] 있음 😌", tone: "calm", accent: "#4FE3C1" },
      { index: 8, start: 8.667, end: 10.9, text: "난 [[천천히]] 갈 거야~", tone: "calm", accent: "#4FE3C1" },
      { index: 9, start: 10.933, end: 11.667, text: "그래~ [[천천히]] 해~", tone: "calm", accent: "#4FE3C1" },
      { index: 10, start: 11.8, end: 12.433, text: "[[천천히]] 하라며? 😏", tone: "calm", accent: "#4FE3C1" },
      { index: 11, start: 13.133, end: 13.733, text: "[[뭐야]] 이게;;", tone: "gasp", accent: "#FF5F72" },
      { index: 12, start: 14.6, end: 15.833, text: "[[9]]가 없잖아 진짜", tone: "gasp", accent: "#FF5F72" },
      { index: 13, start: 15.867, end: 18.6, text: "나도 [[천천히]] 가는 중~", tone: "calm", accent: "#4FE3C1" },
      { index: 14, start: 20.0, end: 21.1, text: "[[오예]]! 😌", tone: "calm", accent: "#4FE3C1" },
      { index: 15, start: 23.667, end: 24.8, text: "나 [[거의 다]] 했는데?", tone: "calm", accent: "#4FE3C1" },
      { index: 16, start: 24.933, end: 25.833, text: "[[9]] 하나만 더!!", tone: "want", accent: "#FFD400" },
      { index: 17, start: 27.3, end: 28.0, text: "[[9]]!! 나와!!", tone: "want", accent: "#FFD400" },
      { index: 18, start: 28.033, end: 29.0, text: "[[9]] 좀 나와라!!", tone: "want", accent: "#FFD400" },
      { index: 19, start: 29.667, end: 30.833, text: "[[9]]!!!!", tone: "want", accent: "#FFD400" },
      { index: 20, start: 31.767, end: 33.233, text: "[[9]]라고 했는데?", tone: "gasp", accent: "#FF5F72" },
      { index: 21, start: 33.267, end: 34.033, text: "[[1]]?! 😤", tone: "gasp", accent: "#FF5F72", sfx: "p005", sfxVol: 10, sfxAt: 33.3 },
      { index: 22, start: 34.933, end: 37.133, text: "말도 안 돼 ㅋㅋ [[1]]이라니", tone: "gasp", accent: "#FF5F72" },
      { index: 23, start: 38.333, end: 40.067, text: "[[9]]!! [[9]]!!", tone: "want", accent: "#FFD400" },
      { index: 24, start: 40.1, end: 42.2, text: "제발 [[9]]!!!!", tone: "want", accent: "#FFD400" },
      { index: 25, start: 42.3, end: 42.9, text: "[[4]]?!", tone: "gasp", accent: "#FF5F72" },
      { index: 26, start: 42.933, end: 44.4, text: "아 진짜 왜 [[4]]가 나와 😤", tone: "gasp", accent: "#FF5F72" },
      { index: 27, start: 46.133, end: 48.133, text: "아 나 이제 [[끝난]] 것 같아 🥲", tone: "gasp", accent: "#FF5F72" },
      { index: 28, start: 48.467, end: 50.267, text: "그래… [[천천히]] 가자", tone: "gasp", accent: "#FF5F72" },
      { index: 29, start: 50.467, end: 52.067, text: "[[천천히]]… 천천히…", tone: "gasp", accent: "#FF5F72" },
      { index: 30, start: 53.467, end: 55.667, text: "[[안 돼]] 안 돼 안 돼!!", tone: "gasp", accent: "#FF5F72" },
      { index: 31, start: 55.7, end: 56.867, text: "이래서 포기하면 [[안 된댔어]]", tone: "calm", accent: "#4FE3C1", sfx: "p002", sfxVol: 22, sfxAt: 55.62 },
      { index: 32, start: 57.067, end: 59.167, text: "[[역전]]은 있는 거니까", tone: "calm", accent: "#4FE3C1", sfx: "p072", sfxVol: 25, sfxAt: 57.9 },
    ],
    titles: [
      { id: 1, lines: ["[[9]] 하나만 나오면 끝인데", "세상이 이렇게 안 도와줌"], tone: "gasp" },
      { id: 2, lines: ["이기고 있던 사람이", "[[마지막에]] 무너지는 게임"], tone: "gasp" },
      { id: 3, lines: ["규칙은 딱 하나", "[[9]]만 나오면 이김"], tone: "want" },
      { id: 4, lines: ["운빨 100% 게임", "[[멘탈]] 터지는 순간"], tone: "gasp" },
    ],
    bestTitle: 2
  };

  /* 2단계 스타일 스와이프에 '🎬 커플 UNO v2' 한 칸으로 등록 (불러온 편집본의 스타일 이름이 그대로 보이게) */
  if (RS.presets && RS.couplesPreset.style) {
    var has = RS.presets.some(function (p) { return p.id === RS.couplesPreset.style.id; });
    if (!has) RS.presets.push(RS.couplesPreset.style);
  }
})();
