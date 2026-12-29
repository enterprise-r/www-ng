export const feed = {
  title: "enterprise-R blog",
  description: "Blog",
  href: "/blog/rss.xml",
};

export const posts = [
  {
    title: "2,600 commits & wl",
    slug: "wl-2600-commits",
    date: new Date("2026-12-29T00:00:00Z"),
    description:
      "wl 0.2.2 is out. We built wl along the way and are releasing it early: 2,600 commits in 91 days, across 30 repositories with linear histories and signed commits.",
  },
  {
    title: "wl git dojo",
    slug: "wl-dojo",
    date: new Date("2026-12-23T00:00:00Z"),
    description:
      "Welcome to the wl git dojo: nine katas, white belt to green streak, recorded for real.",
  },
  {
    title: "Sitting at the 3top",
    slug: "sitting-at-the-3top",
    date: new Date("2026-12-08T00:00:00Z"),
    description: "3top, how we look at the enterprise-R tree: in 2D, in 3D and in git review.",
  },
  {
    title: "R-log issue one 202611.24",
    slug: "r-log-issue-one-202611-24",
    date: new Date("2026-11-24T00:00:00Z"),
    description: "R-log issue one 202611.24",
  },
  {
    title: "Hello world",
    slug: "hello-world",
    date: new Date("2026-11-24T12:51:13+01:00"),
    description: "hello world",
  },
];

export function postHref(post: { slug: string }) {
  return `/blog/${post.slug}/`;
}

export function postBySlug(slug: string) {
  const post = posts.find((p) => p.slug === slug);
  if (!post) throw new Error(`Unknown post: ${slug}`);
  return post;
}
