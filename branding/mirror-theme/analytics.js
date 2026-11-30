/* Mirror of China: restricted, optional analytics. No form values or query strings. */
(() => {
  'use strict';
  const WEBSITE = '5635d27a-c157-462a-b3c7-e770a8560e3a';
  const HOST = 'banan333.github.io';
  const BASE = '/mirror-of-china/';
  if (location.protocol !== 'https:' || location.hostname !== HOST || !location.pathname.startsWith(BASE)) return;
  const allowed = () => navigator.doNotTrack !== '1' && window.doNotTrack !== '1' && navigator.globalPrivacyControl !== true;
  if (!allowed()) return;
  const lang = document.documentElement.lang.toLowerCase().startsWith('zh') ? 'zh' : 'ru';
  const names = new Set(['nav_admissions','nav_life','nav_knowledge','nav_platforms','language_ru','language_zh','faq_search','faq_open','faq_category','faq_mode','assistant_interaction','assistant_result','assistant_plan_open','checklist_task_toggle','official_link','platform_link','external_link','open_data_download']);
  const path = location.pathname.replace(/\/index\.html$/, '/');
  // Final guard for every tracker payload. Never transmit raw search/hash/referrer or event data.
  window.mirrorAnalyticsBeforeSend = (type, payload) => {
    if (!allowed() || type !== 'event' || !payload) return false;
    const out = { website: WEBSITE, hostname: HOST, url: path, title: document.title };
    for (const k of ['screen', 'language']) if (typeof payload[k] === 'string') out[k] = payload[k];
    if (document.referrer) {
      try { const r = new URL(document.referrer); if (['https:','http:'].includes(r.protocol)) out.referrer = r.origin; } catch (_) {}
    }
    if (payload.name) {
      if (!names.has(payload.name)) return false;
      out.name = payload.name;
      out.data = { site_language: lang };
    }
    return out;
  };
  // No automatic pageview/click/error tracking. We send a single pageview and allowlisted events.
  const tracker = document.createElement('script');
  tracker.src = 'https://cloud.umami.is/script.js';
  tracker.async = true;
  tracker.referrerPolicy = 'no-referrer';
  for (const [k,v] of Object.entries({'data-website-id':WEBSITE,'data-domains':HOST,'data-auto-track':'false','data-exclude-search':'true','data-exclude-hash':'true','data-do-not-track':'true','data-before-send':'mirrorAnalyticsBeforeSend'})) tracker.setAttribute(k,v);
  const track = name => {
    if (!allowed() || (name && !names.has(name)) || typeof window.umami?.track !== 'function') return;
    try { const p = name ? window.umami.track(name) : window.umami.track(); if (p?.catch) p.catch(() => {}); } catch (_) {}
  };
  tracker.onload = () => track();
  document.head.appendChild(tracker);
  let searchTimer, started = false, completed = false;
  const wizard = document.querySelector('#v5-root[data-mode="wizard"]');
  document.addEventListener('input', event => {
    if (!event.isTrusted || event.target.id !== 'search') return;
    clearTimeout(searchTimer);
    if (event.target.value.trim()) searchTimer = setTimeout(() => track('faq_search'), 900);
  });
  document.addEventListener('change', event => {
    if (!event.isTrusted || !(event.target instanceof Element)) return;
    if (wizard && event.target.closest('#v5-application') && !started) { started = true; track('assistant_interaction'); }
    if (event.target.matches('.v5-subtask input[type="checkbox"]')) track('checklist_task_toggle');
  }, true);
  if (wizard && typeof MutationObserver !== 'undefined') {
    new MutationObserver(() => {
      if (!started || completed) return;
      const result = wizard.querySelector('.v5-result');
      if (result && !result.hidden) { completed = true; track('assistant_result'); }
    }).observe(wizard, {subtree:true, childList:true, attributes:true, attributeFilter:['hidden']});
  }
  document.addEventListener('click', event => {
    if (!event.isTrusted || !(event.target instanceof Element)) return;
    const t = event.target;
    const summary = t.closest('details.faq-card > summary');
    if (summary && !summary.parentElement.open) { track('faq_open'); return; }
    if (t.closest('[data-topic]')) { track('faq_category'); return; }
    if (t.closest('#articles-mode, #faq-mode')) { track('faq_mode'); return; }
    const a = t.closest('a[href]');
    if (!a) return;
    const switcher = a.closest('.langs, .mirror-langs');
    if (switcher && a.lang) {
      const to = a.lang.toLowerCase().startsWith('zh') ? 'zh' : 'ru';
      if (to !== lang) track('language_' + to);
      return;
    }
    const nav = a.closest('nav.navlinks, nav.mirror-navlinks');
    if (nav) { const i = Array.from(nav.querySelectorAll('a')).indexOf(a); if (i >= 0 && i < 4) track(['nav_admissions','nav_life','nav_knowledge','nav_platforms'][i]); return; }
    let u;
    try { u = new URL(a.href); } catch (_) { return; }
    if (wizard && u.origin === location.origin && /\/checklist\/(?:index\.html)?$/.test(u.pathname)) { track('assistant_plan_open'); return; }
    if (u.origin === location.origin && /\/open-data\/[^/]+\.(?:json|jsonl|csv|md)$/i.test(u.pathname)) { track('open_data_download'); return; }
    if (['http:', 'https:'].includes(u.protocol) && u.origin !== location.origin) {
      if (/(^|\.)(?:rut-miit\.ru|miit\.ru|rut\.digital)$/i.test(u.hostname)) track('official_link');
      else if (a.closest('.mc-portal-card')) track('platform_link');
      else track('external_link');
    }
  }, true);
})();
