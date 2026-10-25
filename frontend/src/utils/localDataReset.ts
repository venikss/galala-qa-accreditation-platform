// This epoch accompanies the explicitly requested local demo database reset.
// Once per browser, remove old project data while preserving locale/preferences.
const RESET_EPOCH = 'latest-files-demo-2026-10-24-v2';
export function resetPreviousLocalData() {
  if (localStorage.getItem('galala-data-reset-epoch') === RESET_EPOCH) return;
  for (const storage of [localStorage, sessionStorage]) {
    for (let index=storage.length-1;index>=0;index--) {
      const key=storage.key(index);
      if (key && (key.startsWith('galala-course-') || key.startsWith('galala-qa-workspace') || key==='galala-active-course' || key==='galala-user-id')) storage.removeItem(key);
    }
  }
  if ('indexedDB' in window) window.indexedDB.deleteDatabase('galala-quality-assurance');
  localStorage.setItem('galala-data-reset-epoch',RESET_EPOCH);
}
