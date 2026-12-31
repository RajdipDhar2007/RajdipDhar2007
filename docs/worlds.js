/* The planets of Project World: one for every repository, no two alike. New repositories get a planet of their own from their name. */
window.WORLDS = (() => {
'use strict';
const EARTH = ['#04142E', '#0E5A78', '#3F6B2C', '#B99A62', '#8A7A68'];
const BY_NAME = {
  'Periodic Table': { kind: 'ice', seed: 3.1, r: 1.0, colors: ['#8FC3DC', '#EEF7FC', '#4F93C4', '#7A3E2C', '#FFFFFF'], air: '#8FD8FF', airk: .7, bump: 7, clouds: .5, tilt: [.3, .35], ring: { in: 1.45, out: 1.95, color: '#BFD9E6' } },
  'UltimateCraft': { kind: 'terra', seed: 8.4, r: 1.32, colors: EARTH, sea: .52, cap: .84, clouds: .9, air: '#5AA6FF', airk: .95, bump: 10, lights: 2.4, tilt: [.25, -.38] },
  'Rack Up': { kind: 'gas', seed: 5.7, r: 1.5, colors: ['#5A2A12', '#C65A1E', '#F2C894', '#FFF2DC', '#E08A3C'], air: '#FFC890', airk: .45, bump: 2, tilt: [.42, .3], ring: { in: 1.35, out: 2.3, color: '#E8D2B0' } },
  'Backline': { kind: 'gas', seed: 19.4, r: 1.34, colors: ['#2A0608', '#8F1218', '#E2261F', '#FFC24A', '#C3181D'], air: '#FF9A5A', airk: .6, bump: 2, tilt: [.35, -.3], ring: { in: 1.4, out: 2.05, color: '#E8AC45' } },
  'AttendTrack': { kind: 'terra', seed: 21.9, r: 1.05, colors: ['#02222E', '#1FA3A0', '#2E7A3C', '#D8C08A', '#7C8078'], sea: .61, cap: .93, clouds: .75, air: '#6FE0D8', airk: .9, bump: 9, lights: 1.8, tilt: [-.2, .2] },
  'TaskFlow': { kind: 'gas', seed: 12.6, r: 1.22, colors: ['#1C2352', '#4B4FA6', '#B9B4E6', '#F1ECFA', '#7A6CC8'], air: '#A8A4FF', airk: .6, bump: 2, tilt: [.1, -.5] },
  'Bug Hunter': { kind: 'lava', seed: 4.3, r: 1.1, colors: ['#0E0B0B', '#1E1816', '#362B26', '#54453C', '#7A6858'], air: '#FF6A2A', airk: .5, bump: 13, clouds: .3, lights: -2.6, hot: '#FF7A2E', tilt: [.3, .1] },
  'IndicDLP Live': { kind: 'rock', seed: 17.2, r: .98, colors: ['#4A1E10', '#8E3E1E', '#C26A38', '#E09A5E', '#F0C290'], canyons: .9, cap: .9, dunes: .8, clouds: .4, air: '#FFB48A', airk: .5, bump: 12, tilt: [.35, .2] },
  'Red Tape Navigator': { kind: 'rock', seed: 31.5, r: .92, colors: ['#2E0D0A', '#6A1E16', '#A33A26', '#C86A4A', '#E8B49A'], canyons: 1, craters: .35, air: '#FF8E70', airk: .35, bump: 12, tilt: [-.3, .25] },
  'Loci': { kind: 'terra', seed: 44.8, r: 1.12, colors: ['#1A0F38', '#5B3FA0', '#7A4A86', '#D8A0B8', '#5E5070'], sea: .48, cap: .9, clouds: .6, air: '#C79AFF', airk: .85, bump: 11, tilt: [.2, .45] },
  'Meridian': { kind: 'gas', seed: 27.3, r: 1.42, colors: ['#0C3A34', '#1E7A66', '#8FD4B4', '#EAF7EC', '#3AA47E'], air: '#8FF0C8', airk: .6, bump: 2, tilt: [.5, -.2], ring: { in: 1.5, out: 1.8, color: '#9FC8B8' } },
  'MathForge': { kind: 'rock', seed: 52.1, r: .86, colors: ['#3A3836', '#6E6A66', '#9A958E', '#BEB8AE', '#DCD8D0'], canyons: 0, craters: 1, airk: 0, bump: 15, tilt: [.1, .1] },
  'Python Crash Course': { kind: 'haze', seed: 9.9, r: 1.04, colors: ['#8A5A1E', '#C8923C', '#EBCB7E', '#FBEBBE', '#D8A850'], air: '#FFE09A', airk: .8, bump: 2, tilt: [.15, -.15] },
  'IDEAS Quiz': { kind: 'ice', seed: 36.6, r: .84, colors: ['#C8D4CE', '#F6FAF4', '#8FC8A8', '#3E7A5A', '#FFFFFF'], air: '#B8F5D2', airk: .6, bump: 8, clouds: .3, tilt: [-.4, .1] },
  'Data Science 2026': { kind: 'terra', seed: 63.7, r: 1.0, colors: ['#041A2A', '#17718E', '#6E7A34', '#D9A860', '#96643C'], sea: .44, cap: .8, clouds: .55, air: '#8CC4FF', airk: .8, bump: 11, lights: 2.2, tilt: [.35, -.3] },
  'Data Analytics': { kind: 'gas', seed: 71.4, r: 1.16, colors: ['#123A5A', '#2E7AA8', '#A8D4E8', '#F2FAFD', '#4F9CC8'], air: '#9AD8FF', airk: .7, bump: 1.6, tilt: [1.2, .3], ring: { in: 1.6, out: 1.72, color: '#C8DCE8' } }
};
const hue = (h, s, l) => { const f = n => { const k = (n + h / 30) % 12, a = s * Math.min(l, 1 - l); return Math.round(255 * (l - a * Math.max(-1, Math.min(k - 3, 9 - k, 1)))).toString(16).padStart(2, '0'); }; return '#' + f(0) + f(8) + f(4); };
return name => {
  if (BY_NAME[name]) return BY_NAME[name];
  let h = 2166136261; for (const c of name) h = Math.imul(h ^ c.charCodeAt(0), 16777619) >>> 0;
  const q = n => ((h >>> n) % 101) / 100, H = h % 360, kind = ['terra', 'gas', 'rock', 'ice', 'haze', 'gas', 'terra'][h % 7], air = hue(H, .8, .75);
  const ramp = [.12, .3, .55, .85, .45].map((l, i) => hue((H + i * 9) % 360, .5, l));
  return { kind, seed: 80 + (h % 9973) / 71, r: .85 + .4 * q(3), colors: kind === 'terra' ? [hue(H, .7, .1), hue(H, .6, .35), ...EARTH.slice(2)] : ramp, sea: .44 + .16 * q(5), canyons: q(7), craters: kind === 'rock' ? q(9) : 0, cap: .78 + .2 * q(11), clouds: kind === 'terra' ? .7 : .3, air, airk: .6, bump: kind === 'gas' || kind === 'haze' ? 2 : 11, lights: kind === 'terra' ? 2 : 0, tilt: [q(13) - .4, q(15) - .5], ring: q(17) > .7 ? { in: 1.4, out: 1.7 + .5 * q(19), color: hue(H, .25, .78) } : undefined };
};
})();
