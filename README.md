# www.enterprise-r.com

The enterprise-R website. Built with [Astro](https://astro.build), plain HTML/CSS, no
frameworks.

Sources for the site live at `r/projects/foundation`. Brand files are branding v1.2.2, copied
unedited from its release zip by `scripts/vendor-branding.sh`, which maps each to its place in
the site and checks it by `vendor/MANIFEST`.

Pages: Home (`/`), About (`/about/`), Login (`/r/`), 404 (`/404.html`) and `/showcase/`. The
showcase is the web UI, linked from the login page. It is `noindex` and not in the sitemap.
`/login/` redirects to `/r/`. Nav links say Login. On `/r/` the breadcrumb says Login until
Enter, then `demo@ra.hq`.

## Where things are

| To change…                                | Edit                                                                                                                                                                                                                                            |
| ----------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Page text (title, heading, contact email) | the `page` block at the top of the page in `src/pages/`                                                                                                                                                                                         |
| Logo and favicons                         | `public/assets/`. The root breadcrumb shows `public/assets/logo-wide-black.svg` from 48rem and `public/assets/logo-compact-black.svg` below                                                                                                     |
| Styles                                    | `src/styles/`: `src/styles/palette.css` (colours), `theme/` (Dark-R), `src/styles/bar.css` (title bar), `src/styles/footer.css`, `src/styles/home.css`, `src/styles/about.css`, `src/styles/login.css`, `src/styles/showcase.css` (style guide) |
| Shared head, title bar and navigation     | `src/layouts/Base.astro`                                                                                                                                                                                                                        |
| Social links                              | the `social` list in `src/components/Footer.astro`                                                                                                                                                                                              |
| Showcase sections and tutorial notes      | `src/components/showcase/`, one component per section, put in order by `src/pages/showcase.astro`                                                                                                                                               |
| Blog posts                                | `src/blog.ts` lists them, one page each in `src/pages/blog/`, images in `public/blog/<slug>/`. `src/components/Lightbox.astro` opens a post's images one by one                                                                                 |
| The wl dojo post                          | `src/components/WlKatas.astro` replays `src/components/wl-katas/katas.json`, recorded by `scripts/wl-katas/record.py` from the story in `scripts/wl-katas/katas.py`                                                                             |
| Home terminal                             | `src/components/HomeWait.astro` and `src/styles/home.css`                                                                                                                                                                                       |
| Page not found                            | `src/pages/404.astro` and `src/components/NotFound.astro`. The look is `src/styles/home.css`                                                                                                                                                    |
| Search engines                            | `src/pages/robots.txt.ts`, and the indexed pages in `src/pages/sitemap.xml.ts`                                                                                                                                                                  |
| Fonts                                     | `src/styles/fonts/woff2/`. The theme loads them from `../fonts/woff2/`                                                                                                                                                                          |
| Custom domain                             | repo Settings → Pages → Custom domain (Pages source is GitHub Actions, so there is no `CNAME` file)                                                                                                                                             |

A new page is a file in `src/pages/` that uses the `Base` layout. About imports
`src/styles/about.css`. Login imports `src/styles/login.css`.

## Sites

This repository is the code for the company site. The staging preview is
`https://ng.enterprise-r.com/` and production is `https://www.enterprise-r.com/`. How they are
deployed and promoted, with their variables, is in `r/sys/github/repositories/www-ng.md`.

Company links in the content (QR, footer, contact) stay `www.enterprise-r.com` on both sites.

## Deploy

A push to `main` or to a branch starting with `www`, a `/ff` land included, runs
`.github/workflows/deploy.yml`, which builds the site and publishes it to GitHub Pages in about
a minute. The preview shows the last push. Files can be edited on github.com. A CI build
without `SITE_URL` fails. Settings → Pages → Source must be **GitHub Actions**.

## Local (optional, Node 24)

```sh
npm ci
npm run dev      # http://127.0.0.1:4321
npm run build    # output in dist/; SITE_URL defaults to http://127.0.0.1:4321
```

## Pages

The bar is the theme's app bar (`src/styles/theme/bar.css`): breadcrumbs on the left, links on
the right. The root crumb is the black logo, as tall as the crumb: wide from 48rem, compact
below, on the theme's root crumb fill and hover. On Home that crumb is the page heading (`h1`)
and does not navigate. Breadcrumbs show the active page. A page that also has a nav button
leaves the nav while you are on it and shows there as the self-link. On Home the right nav is
About and Login. On About it is Login. On Login it is About.

hyper-j is the site wallpaper, set once in `src/styles/bar.css`. The style guide and the login
page keep the flat page colour. Home and the 404 each have their own terminal
(`src/components/HomeWait.astro`, `src/components/NotFound.astro`). They share the look
(`src/styles/home.css`) and a mote field (`src/components/Motes.astro`). The 404 turns the
terminal 45 degrees. About's plates are in `src/styles/about.css`. About shows the QR code
small at the bottom left; a click opens it large in a dialog, and a click, Escape or the
backdrop closes it.

The footer is a slim stripe: LinkedIn, X and GitHub, inline paths from Simple Icons (CC0). On a
short page it sits at the bottom of the window. On the wallpaper the stripe is open and the
icons switch to Foreground, so they stay legible on the page behind the stripe.

## Notice for enterprise-R members and bots

This repository is public. Anyone working here follows the stricter public-repository rule at
`r/docs/system/git.md`. Internal details are referenced only as R-Sys paths, never as private
URLs and never by copying their contents.
