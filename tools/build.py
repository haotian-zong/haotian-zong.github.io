"""Render the website as ordinary, portable HTML. Uses only the standard library."""

from hashlib import sha256
from html import escape
from pathlib import Path
import json

BASE = Path(__file__).resolve().parents[1]
OUT = BASE / "docs"
OUT.mkdir(exist_ok=True)


def read(name):
    return json.loads((BASE / "content" / (name + ".json")).read_text(encoding="utf-8"))


profile = read("profile")
papers = {p["id"]: p for p in read("papers") if p["group"] == "publications"}
notes = read("notes")
career = read("career")
name = profile["name"]
nav = {
    "index": "About",
    "research": "Research",
    "experience": "Experience",
    "talks": "Talks",
    "teaching": "Teaching",
    "service": "Service",
}
email = profile["email"]
stylesheet_version = sha256((OUT / "style.css").read_bytes()).hexdigest()[:12]


def link(url, label, style=""):
    if not url:
        return escape(label)
    cls = ' class="' + escape(style) + '"' if style else ''
    return f'<a href="{escape(url)}"{cls}>{escape(label)}</a>'


def group(items):
    return "\n".join(items)


def section(title, content, ident, more=""):
    return f'''<section id="{ident}" aria-labelledby="{ident}-label">
      <div class="section-heading"><h2 id="{ident}-label">{escape(title)}</h2>{more}</div>
      {content}
    </section>'''


def intro(title, actions=""):
    return f'<div class="page-heading"><h1>{escape(title)}</h1>{actions}</div>'


def contact():
    return f'''<div class="contact">
      {link('mailto:' + email, 'Email')}
      {link(profile["scholar"], 'Google Scholar')}
      {link(profile["linkedin"], 'LinkedIn')}
    </div>'''


def render(page, content, description):
    home = page == "index"
    title = name + ' · Johns Hopkins University' if home else nav[page] + ' · ' + name
    items = []
    for dest, label in nav.items():
        current = ' aria-current="page"' if page == dest else ''
        items.append(f'<a href="{dest}.html"{current}>{label}</a>')
    wordmark = '' if home else '<a class="wordmark" href="index.html"><strong>Haotian</strong> Zong</a>'
    html = f'''<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{escape(title)}</title>
  <meta name="description" content="{escape(description)}">
  <meta name="author" content="{escape(name)}">
  <meta name="theme-color" content="#ffffff">
  <link rel="icon" href="mark.svg" type="image/svg+xml">
  <link rel="stylesheet" href="style.css?v={stylesheet_version}">
</head>
<body class="{page}" id="top">
  <a class="skip" href="#main">Skip to content</a>
  <header>
    <div class="wrap header-inner">
      {wordmark}
      <nav class="primary" aria-label="Main">{group(items)}</nav>
      {contact()}
    </div>
  </header>
  <main class="wrap" id="main">
    {content}
  </main>
  <footer class="wrap">
    <div class="end"><span>© 2026 {escape(name)}</span><a href="#top">Back to top ↑</a></div>
  </footer>
</body>
</html>
'''
    (OUT / (page + '.html')).write_text(html, encoding='utf-8')


def author_byline(p, featured):
    result = []
    for author in p["authors"]:
        person = escape(author).replace(' ', '&nbsp;')
        if author == name:
            person = f'<strong>{person}</strong>'
        marks = []
        if author in p["equal"]:
            marks.append('*')
        if author == name and p["corresponding"] and not featured:
            marks.append('†')
        if marks:
            person += '<sup>' + ''.join(marks) + '</sup>'
        result.append(person)
    full = f'<p class="authors">{", ".join(result)}</p>'
    preview = p.get("authorPreview")
    if not preview or preview["first"] + preview["last"] >= len(result):
        return full

    abbreviated = result[:preview["first"]] + ["…"] + result[len(result) - preview["last"]:]
    return f'''<div class="expandable-byline">
          <p class="authors">{", ".join(abbreviated)}</p>
          <details class="author-list">
            <summary><span class="show-authors">Show all {len(result)} authors</span><span class="hide-authors">Show fewer authors</span></summary>
            {full}
          </details>
        </div>'''


def resources(p, featured):
    url = p["url"]
    items = []
    arxiv = 'arxiv.org/abs/' in url
    if not featured:
        if p.get('pdf'):
            items.append(link(p['pdf'], 'PDF'))
        elif arxiv:
            items.append(link(url.replace('/abs/', '/pdf/'), 'PDF'))
    if arxiv:
        items.append(link(url, 'arXiv'))
    elif 'alphaxiv.org' in url:
        items.append(link(url, 'alphaXiv'))
    else:
        items.append(link(url, 'Article'))
    if p.get('openreview'):
        items.append(link(p['openreview'], 'OpenReview'))
    data = notes.get(p['id'], {}).get('data')
    if data:
        items.append(link(data, 'Dataset'))
    return items


def paper(pid, featured=False):
    p = papers[pid]
    note = notes.get(pid, {})
    year = str(p["year"] or '')
    venues = []
    if featured and note.get('shortVenue'):
        venues = [escape(note['shortVenue'])]
    else:
        for i, venue in enumerate(p["venues"]):
            if p['venueUrl'] and i == 0:
                venues.append(link(p['venueUrl'], venue.replace(' [Spotlight]', ' · Spotlight')))
            else:
                venues.append(escape(venue))
    venue_block = group(f'<p class="venue">{v}</p>' for v in venues)
    actions = resources(p, featured)
    if featured and p["equal"]:
        actions.append('<span class="credit">* Equal contribution</span>')
    abstract = ''
    if note.get("abstractHtml"):
        label = escape(note.get("abstractLabel", "Abstract"))
        paragraphs = group(f'<p>{paragraph}</p>' for paragraph in note["abstractHtml"])
        abstract = f'''<details class="abstract">
          <summary>{label}</summary>{paragraphs}
        </details>'''
    links = ''
    if actions or abstract:
        links = '<div class="sources">' + group(actions) + abstract + '</div>'
    title_tag = 'h3' if featured else 'h2'
    title_url = p["url"]
    if p.get("pdf") and p.get("linkTitleToPdf", True):
        title_url = p["pdf"]
    return f'''<article class="paper" id="{pid}">
      <div class="date">{year}</div>
      <div class="citation">
        <{title_tag} class="paper-title">{link(title_url, p["title"])}</{title_tag}>
        {author_byline(p, featured)}
        {venue_block}
        {links}
      </div>
    </article>'''


def home_page():
    advisor = link(profile['advisorUrl'], profile['advisor'])
    news = '''<ul class="news-list">
      <li>
        <time class="date" datetime="2026-09">Sep 2026</time>
        <p>I was awarded the <a href="https://engineering.jhu.edu/ams/academics/graduate-studies/doctoral-program/fellowship-information/">Charles and Catherine Counselman Fellowship</a> at Johns Hopkins.</p>
      </li>
      <li>
        <time class="date" datetime="2026-09">Sep 2026</time>
        <p>Our paper <a href="research.html#serendipity">Serendipity Without Intrusiveness</a> was featured as a Spotlight at the NeurIPS 2026 PALM Workshop.</p>
      </li>
      <li>
        <time class="date" datetime="2026-04">Apr 2026</time>
        <p>I was awarded the <a href="https://engineering.jhu.edu/ams/teaching-fellows-program/">Joel Dean Excellence in Teaching Award</a> at Johns Hopkins.</p>
      </li>
      <li>
        <time class="date" datetime="2025-09">Sep 2025</time>
        <p>I co-organized the <a href="https://sites.google.com/view/controlreadinggroup/home">Stochastic Control Reading Group</a> with colleagues at Johns Hopkins, Columbia, and Stanford.</p>
      </li>
    </ul>'''
    selected = group(paper(pid, True) for pid in profile["selected"])
    main = f'''<div class="bio">
      <div class="bio-lead">
        <div>
          <h1><strong>Haotian</strong> Zong</h1>
          <p>I’m a PhD candidate in Applied Mathematics and Statistics at Johns Hopkins University, where I’m fortunate to be advised by {advisor}. My research lies at the intersection of sequential decision-making under uncertainty and trustworthy AI. I also work closely with <a href="https://gillianhadfield.org/">Gillian K. Hadfield</a> and <a href="https://renyuanxu.github.io/">Renyuan Xu</a>. I collaborate with industry partners at Capital One and Amazon.</p>
        </div>
        <img class="portrait" src="haotian-zong.jpg" width="600" height="598" alt="Haotian Zong">
      </div>
      <p>I earned a BS in Statistics and a BA in Economics at the University of Chicago, graduating <em>summa cum laude</em>. Outside of research, I enjoy tennis, photography, and watching Formula One.</p>
    </div>
    {contact()}
    {section("news", news, "news")}
    {section("selected research", selected, "selected", link("research.html", "All research →", "more"))}
    '''
    render('index', main, 'Haotian Zong, PhD candidate in Applied Mathematics and Statistics at Johns Hopkins University. Research on sequential decision-making under uncertainty and trustworthy AI.')


def research_page():
    scholar = link(profile['scholar'], 'Google Scholar ↗', 'more mobile-scholar')
    out = f'''<div class="page-heading" id="publications">
      <h1 id="publications-label">publications</h1>{scholar}
    </div>
    <p class="legend">* Equal contribution &nbsp; · &nbsp; † Corresponding author</p>
    {group(paper(pid) for pid in papers)}'''
    render('research', out, 'Publications by Haotian Zong and collaborators, with abstracts and links to the published work.')


def row(date, heading, detail=''):
    return f'''<div class="entry">
      <div class="date">{escape(date)}</div>
      <div>
        <h3>{heading}</h3>
        {f'<p class="detail">{detail}</p>' if detail else ''}
      </div>
    </div>'''


def experience_page():
    experience = career["experience"]
    education = []
    for entry in experience["education"]:
        degree = escape(entry["degree"])
        if entry.get("honors"):
            degree += f', <em>{escape(entry["honors"])}</em>'
        if entry.get("distinction"):
            degree += '<br>' + escape(entry["distinction"])
        if entry.get("showPhdAdvisor"):
            degree += '<br>Advised by ' + link(profile["advisorUrl"], profile["advisor"])
        education.append(row(entry["dates"], escape(entry["institution"]), degree))
    industry = group(
        row(role["dates"], escape(role["company"]), escape(role["position"]))
        for role in experience["industry"]
    )
    research = group(
        row(role["dates"], escape(role["position"]),
            f'{escape(role["affiliation"])}<br>Supervised by {escape(role["supervisor"])}')
        for role in experience["research"]
    )
    out = intro("experience")
    out += section("education", group(education), "education")
    out += section("industry experience", industry, "industry-experience")
    out += section("research experience", research, "research-experience")
    render("experience", out, "Haotian Zong’s education, industry positions and research appointments.")


def talks_page():
    items = career["talks"]
    talk_ids = {p["title"]: k for k, p in papers.items()}
    out = intro('talks & posters')
    for kind, label, ident in [('Contributed talk or poster', 'contributed talks & posters', 'contributed'),
                               ('Invited talk', 'invited talks', 'invited')]:
        by_title = {}
        for t in items:
            if t["type"] == kind:
                by_title.setdefault(t['title'], []).append(t)
        blocks = []
        for index, (title, events) in enumerate(by_title.items(), 1):
            tid = talk_ids.get(title, f'{ident}-{index}')
            venues = group(f'<li><span class="date">{e["dates"]}</span><span>{link(e.get("url"), e["venue"])}</span></li>' for e in events)
            link_title_to_research = title in talk_ids and all(e.get("linkTitleToResearch", True) for e in events)
            heading = link(f"research.html#{tid}" if link_title_to_research else None, title)
            blocks.append(f'<li><article id="{tid}" class="talk"><h3>{heading}</h3><ul>{venues}</ul></article></li>')
        out += section(label, f'<ul class="talk-list" role="list">{group(blocks)}</ul>', ident)
    render('talks', out, 'Invited and contributed presentations by Haotian Zong at INFORMS, SIAI, ECMF, Johns Hopkins and EC.')


def teaching_page():
    out = intro('teaching')
    out += '<p class="award-note">I received the Joel Dean Excellence in Teaching Award at Johns Hopkins in 2026.</p>'
    contents = []
    for school in ['Johns Hopkins University', 'University of Chicago']:
        courses = [t for t in career["teaching"] if t['organization'] == school]
        contents.append(f'<h2 class="school">{school}</h2><p class="detail">{courses[0]["role"]}</p>')
        for t in courses:
            contents.append(row(t['dates'], escape(t['course']), t['code']))
    out += f'<section id="courses" aria-label="Teaching experience">{group(contents)}</section>'
    # The previous combined page was shared with links to these sections.
    out += '''<script>
      function redirectMovedServiceSection() {
        const movedSections = ["#reviewing", "#reviewing-label", "#service", "#service-label"];
        if (movedSections.includes(location.hash)) {
          location.replace("service.html" + location.hash);
        }
      }
      window.addEventListener("hashchange", redirectMovedServiceSection);
      redirectMovedServiceSection();
    </script>'''
    render('teaching', out, 'Haotian Zong’s teaching assistantships at Johns Hopkins University and grading experience at the University of Chicago.')


def service_page():
    out = intro('service')
    reviewing = [r for r in career['service'] if r['role'] == 'Referee']
    out += section("review", group(row(r["dates"], escape(r['organization'])) for r in reviewing), 'reviewing')
    out += section("academic & community service",
                   group(row(s["dates"], link(s.get("url"), s['role']), escape(s['organization']))
                         for s in career['service'] if s['role'] != 'Referee'), "service")
    render('service', out, 'Conference and workshop reviewing, academic service, and community roles held by Haotian Zong.')


if __name__ == '__main__':
    home_page()
    research_page()
    experience_page()
    talks_page()
    teaching_page()
    service_page()
