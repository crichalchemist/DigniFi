/**
 * The site footer links to the source on every route (DigniFi is AGPL-3.0-or-later).
 */

import { render, screen } from '@testing-library/react';
import { axe } from 'vitest-axe';
import App from './App';

const SOURCE_URL = 'https://github.com/crichalchemist/DigniFi';

function renderAt(path: string) {
  window.history.pushState({}, '', path);
  return render(<App />);
}

describe('Source code link', () => {
  it('a visitor on a public page can reach the source', () => {
    renderAt('/terms');
    expect(screen.getByRole('link', { name: 'Source code' })).toHaveAttribute('href', SOURCE_URL);
  });

  it('a signed-in filer can reach the source', async () => {
    localStorage.setItem('refresh_token', 'refresh-token');
    renderAt('/filing-fee');
    await screen.findByRole('button', { name: 'Sign out' });
    expect(screen.getByRole('link', { name: 'Source code' })).toHaveAttribute('href', SOURCE_URL);
  });

  it('the landing page has exactly one contentinfo landmark', async () => {
    const { container } = renderAt('/');
    expect(screen.getAllByRole('contentinfo')).toHaveLength(1);
    expect(screen.getByRole('link', { name: 'Source code' })).toBeInTheDocument();
    // Only the contentinfo rules: the landing page already has two banners (pre-existing).
    const results = await axe(container, {
      runOnly: ['landmark-no-duplicate-contentinfo', 'landmark-contentinfo-is-top-level'],
    });
    expect(results).toHaveNoViolations();
  });

  it('a wizard page has exactly one contentinfo landmark, the site footer', async () => {
    localStorage.setItem('refresh_token', 'refresh-token');
    renderAt('/intake');
    await screen.findByRole('button', { name: 'Sign out' });
    // The wizard's Continue button lives in its own footer; wait for it to render.
    await screen.findByRole('button', { name: /continue|next/i });
    const landmarks = screen.getAllByRole('contentinfo');
    expect(landmarks).toHaveLength(1);
    expect(landmarks[0]).toContainElement(screen.getByRole('link', { name: 'Source code' }));
  });
});

describe('Old links', () => {
  // §3: the fee-waiver page is gone, and a link to it (a bookmark, an old email) still lands
  it('an old link to the fee-waiver page opens the filing-fee page', async () => {
    localStorage.setItem('refresh_token', 'refresh-token');
    renderAt('/fee-waiver');
    expect(
      await screen.findByRole('heading', { level: 1, name: 'How you will pay the filing fee' })
    ).toBeInTheDocument();
    expect(window.location.pathname).toBe('/filing-fee');
  });

  // §3, I16, I17: a retired page's old link (a bookmark, an old email, a history entry) still lands
  it.each([
    ['a forms questions page', '/ask/form_107'],
    ['the SOFA page', '/sofa'],
  ])('an old link to %s opens the forms dashboard', async (_name, path) => {
    localStorage.setItem('refresh_token', 'refresh-token');
    localStorage.setItem('current_session_id', '1');
    const depth = window.history.length;
    renderAt(path);
    expect(
      await screen.findByRole('heading', { level: 1, name: 'Your Court Forms' })
    ).toBeInTheDocument();
    expect(window.location.pathname).toBe('/forms');
    // replace: renderAt's own pushState adds the one entry, the redirect none
    expect(window.history.length).toBe(depth + 1);
  });

  it.each([
    ['forms questions', '/ask/form_107'],
    ['SOFA', '/sofa'],
  ])(
    'a signed-out visitor following an old %s link meets the sign-in page',
    async (_name, path) => {
      renderAt(path);
      expect(
        await screen.findByRole('heading', { level: 1, name: 'Welcome back' })
      ).toBeInTheDocument();
      expect(window.location.pathname).toBe('/login');
    }
  );
});
