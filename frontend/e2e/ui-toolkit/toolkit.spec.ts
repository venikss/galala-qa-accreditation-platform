import { expect, test } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';

for (const story of ['buttons', 'existing-components', 'chart', 'motion']) {
  test(`${story} has no automated WCAG A/AA violations`, async ({ page }) => {
    await page.goto(`/iframe.html?id=ui-toolkit-foundations--${story}&viewMode=story`);
    await expect(page.locator('.toolkit-preview')).toBeVisible();
    const results = await new AxeBuilder({ page }).include('.toolkit-preview')
      .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa']).analyze();
    expect(results.violations).toEqual([]);
  });
}

for (const arabic of [false, true]) {
  test(`dialog supports keyboard focus and Escape (${arabic ? 'Arabic' : 'English'})`, async ({ page }) => {
    const story = arabic ? 'arabic-dialog' : 'accessible-dialog';
    await page.goto(`/iframe.html?id=ui-toolkit-foundations--${story}&viewMode=story`);
    const trigger = page.getByRole('button', { name: arabic ? 'فتح المعاينة' : 'Open preview' });
    await trigger.focus();
    await page.keyboard.press('Enter');
    const dialog = page.getByRole('dialog');
    await expect(dialog).toBeVisible();
    await expect(dialog).toHaveAttribute('dir', arabic ? 'rtl' : 'ltr');
    const close = dialog.getByRole('button', { name: arabic ? 'إغلاق' : 'Close preview' });
    await expect(close).toBeFocused();
    await page.keyboard.press('Tab');
    await expect(close).toBeFocused();
    const results = await new AxeBuilder({ page }).include('[role="dialog"]')
      .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa']).analyze();
    expect(results.violations).toEqual([]);
    await page.keyboard.press('Escape');
    await expect(dialog).not.toBeVisible();
    await expect(trigger).toBeFocused();
  });
}
