/**
 * The site footer links to the source on every route (DigniFi is AGPL-3.0-or-later).
 */

import { render, screen, waitFor } from '@testing-library/react';
import { axe } from 'vitest-axe';
import { http, HttpResponse } from 'msw';
import App from './App';
import { server } from './test/mocks/server';
import { priyaPage } from './test/fixtures/meansPage';
import { FORM_122A2_TITLE } from './constants/formText';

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
    renderAt('/forms');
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
  // §3, I16, I17: a retired page's old link (a bookmark, an old email, a history entry) still lands
  it.each([
    ['the filing-fee page', '/filing-fee', 'How you will pay the filing fee'],
    ['the fee-waiver page', '/fee-waiver', 'How you will pay the filing fee'],
    ['the exemptions page', '/exemptions', 'The property you claim as exempt'],
    ['the Form 122A-2 page', '/means-test', FORM_122A2_TITLE],
  ])('each old link opens its step: %s', async (_name, path, heading) => {
    localStorage.setItem('refresh_token', 'refresh-token');
    localStorage.setItem('current_session_id', '1');
    const depth = window.history.length;
    renderAt(path);
    expect(await screen.findByRole('heading', { level: 3, name: heading })).toBeInTheDocument();
    // The wizard drops the `step` it was linked to, in place: the filer is on /intake with a
    // bare address, and the redirect and that drop add no history entry beyond renderAt's own
    await waitFor(() => expect(window.location.search).toBe(''));
    expect(window.location.pathname).toBe('/intake');
    expect(window.history.length).toBe(depth + 1);
  });

  // The dashboard's line 43 link kept its hash when the page became a step: the wizard opens on
  // Means test and puts the focus on line 43, as the old page did
  it('an old link to line 43 on the Form 122A-2 page opens the step with line 43 focused', async () => {
    server.use(
      http.get('http://localhost:8000/api/intake/sessions/:id/means-test/', () =>
        HttpResponse.json(priyaPage())
      )
    );
    localStorage.setItem('refresh_token', 'refresh-token');
    localStorage.setItem('current_session_id', '1');
    renderAt('/means-test#line-43');
    expect(
      await screen.findByRole('heading', { level: 3, name: FORM_122A2_TITLE })
    ).toBeInTheDocument();
    expect(window.location.pathname).toBe('/intake');
    await waitFor(() => expect(document.querySelector('#line-43 legend')).toHaveFocus());
  });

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
