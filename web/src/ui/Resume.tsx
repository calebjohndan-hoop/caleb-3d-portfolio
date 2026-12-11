import { motion } from 'framer-motion'
import { SOCIAL_ICONS } from './SocialIcons'
import { FOCUS_POINTS } from '../data/focusPoints'

const SOCIAL_LINKS = [
  { id: 'github', label: 'GitHub', href: 'https://github.com/calebjohndan-hoop' },
  {
    id: 'linkedin',
    label: 'LinkedIn',
    href: 'https://www.linkedin.com/in/caleb-john-daniel-balakumar',
  },
  { id: 'mail', label: 'Email', href: 'mailto:calebjohndan@gmail.com' },
]

// 履历数据（双语）。英文为译稿，可按需润色。
interface ResumeGroup {
  heading?: string
  logo?: string
  logoImg?: string
  sub?: string
  link?: string
  items?: string[]
  links?: { id: string; label: string; href: string }[]
}
interface ResumeEntry {
  period: string
  place: string
  role?: string
  logo?: { src: string; alt: string }
  points?: string[]
  groups?: ResumeGroup[]
}
const EN_RESUME: { title: string; entries: ResumeEntry[] } = {
    title: 'Résumé',
    entries: [
      {
        period: '2026 – 2030',
        place: 'Chennai Institute of Technology',
        logo: { src: `${import.meta.env.BASE_URL}images/01-university.png`, alt: 'Chennai Institute of Technology' },
        role: 'B.E. in Electronics and Communication Engineering',
        points: [
          'Chennai, India. First-year student building a hybrid ECE and AI skill set',
          'Previously: High School Diploma (PCM with Computer Science), Private International English School, Abu Dhabi, 2012 – 2026',
        ],
      },
      {
        period: '2026 – Now',
        place: 'ECE Student × AI Builder',
        logo: { src: `${import.meta.env.BASE_URL}images/02-role.png`, alt: 'ECE Student × AI Builder' },
        role: 'Projects',
        points: [
          'Audio Accessibility Communicator: Gemini-powered speech aid for people who cannot speak (Python, Streamlit)',
          'NanoALU-4: 4-bit ALU in Verilog on a Tang Nano 9K FPGA, all 4,096 input combinations verified',
          'GateSim: gate-level digital logic simulator in C (Harvard CS50x final project)',
          'AI Clinical Note Auditor: solo AI x Healthcare hackathon entry',
        ],
      },
      {
        period: 'Jul – Aug 2026',
        place: 'MIRAI School of Technology',
        logo: { src: `${import.meta.env.BASE_URL}images/03-employer.png`, alt: 'MIRAI School of Technology' },
        role: 'AI Intern (Virtual) · Prompt Engineering & Software Dev',
        points: [
          'Built and deployed Gemini-powered web tools: chatbots, image generators and resume optimizers',
          'Structured JSON outputs for quiz and flashcard apps; shipped on Vercel, Streamlit Cloud and GitHub with secure API key handling',
        ],
      },
      {
        period: '2022 – 2025',
        place: 'UAE Games 2025',
        logo: { src: `${import.meta.env.BASE_URL}images/04-achievement.png`, alt: 'UAE Games 2025' },
        role: 'Bronze Medal · High Jump · National level, Abu Dhabi',
        points: [
          'ADEK Cup: 1× Silver and 2× Bronze in Track & Field',
          'HackerRank Orchestrate 2026: ranked 162 of 3,062 in a solo AI hackathon',
          'School Sports Meet: 3× Champion across 100m, High Jump and Long Jump',
        ],
      },
      {
        period: 'Next',
        place: 'Focus: VLSI',
        logo: { src: `${import.meta.env.BASE_URL}images/05-focus.png`, alt: 'VLSI' },
        role: 'Chip design, verification and digital logic',
        points: [
          'Verilog · FPGA · testbench verification · C · Python',
          'Goal: an MS in VLSI design abroad. Open to internships',
        ],
        groups: [{ heading: 'Get in touch', links: SOCIAL_LINKS }],
      },
    ],
}
const RESUME = { en: EN_RESUME, zh: EN_RESUME }

// 履历条目依次对应 glb 里的聚焦锚点（相机停靠点），顺序须与 entries 一致。
// 名单是唯一真源，见 data/focusPoints.ts（Scene.tsx 也从那里取）。
const POINT_ORDER = FOCUS_POINTS

const EASE = [0.22, 1, 0.36, 1]
const containerV = {
  hidden: {},
  show: { transition: { staggerChildren: 0.09, delayChildren: 0.04 } },
}
const itemV = {
  hidden: { opacity: 0, y: 26 },
  show: { opacity: 1, y: 0, transition: { duration: 0.75, ease: EASE } },
}

function Group({ group }: { group: ResumeGroup }) {
  const heading = group.link ? (
    <a className="about-link" href={group.link} target="_blank" rel="noopener noreferrer">
      {group.heading}
    </a>
  ) : (
    <span>{group.heading}</span>
  )

  return (
    <motion.div className="tl-group" variants={itemV}>
      <div className="tl-group-head">
        {group.logoImg && (
          <span className="tl-group-logo">
            <img src={group.logoImg} alt={group.heading || ''} loading="lazy" />
          </span>
        )}
        {heading}
        {group.sub && <span className="tl-group-sub">{group.sub}</span>}
      </div>
      {group.items && (
        <ul className="tl-points">
          {group.items.map((it, i) => (
            <li key={i}>{it}</li>
          ))}
        </ul>
      )}
      {group.links && (
        <div className="tl-logos">
          {group.links.map((l) => {
            const Icon = SOCIAL_ICONS[l.id as keyof typeof SOCIAL_ICONS]
            return (
              <a
                key={l.id}
                className="tl-logo"
                href={l.href}
                target="_blank"
                rel="noopener noreferrer"
                aria-label={l.label}
                title={l.label}
              >
                <Icon />
              </a>
            )
          })}
        </div>
      )}
    </motion.div>
  )
}

function Entry({ entry, index }: { entry: ResumeEntry; index: number }) {
  return (
    <motion.div
      className="tl-entry"
      data-point={POINT_ORDER[index]}
      variants={containerV}
      initial="hidden"
      whileInView="show"
      viewport={{ once: true, margin: '-12% 0px -12% 0px' }}
    >
      <motion.span className="tl-dot" variants={itemV} aria-hidden="true" />
      {/* tl-body 包住文字内容（点保持在外做时间轴标记）：移动端可给它加卡片衬底，
          且它紧贴内容高度，不含 tl-entry 用于排布的大 padding。
          用普通 div（非 motion）：framer 变体经 React context 穿透它，叶子元素仍是
          tl-entry 的直接 stagger 子级，入场动画与包裹前完全一致。 */}
      <div className="tl-body">
        <motion.div className="tl-period" variants={itemV}>
          {entry.period}
        </motion.div>
        <motion.div className="tl-head" variants={itemV}>
          {entry.logo && (
            <span className="tl-logo-chip">
              <img src={entry.logo.src} alt={entry.logo.alt} loading="lazy" />
            </span>
          )}
          <h3 className="tl-place">{entry.place}</h3>
        </motion.div>
        {entry.role && (
          <motion.div className="tl-role" variants={itemV}>
            {entry.role}
          </motion.div>
        )}
        {entry.points && (
          <motion.ul className="tl-points" variants={itemV}>
            {entry.points.map((p, i) => (
              <li key={i}>{p}</li>
            ))}
          </motion.ul>
        )}
        {entry.groups && entry.groups.map((g, i) => <Group key={i} group={g} />)}
      </div>
    </motion.div>
  )
}

export default function Resume({ lang }: { lang: 'en' | 'zh' }) {
  const data = RESUME[lang]
  return (
    <section className="resume" lang={lang}>
      <motion.h2
        className="resume-title"
        initial={{ opacity: 0, y: 20 }}
        whileInView={{ opacity: 1, y: 0 }}
        viewport={{ once: true, margin: '-10% 0px' }}
        transition={{ duration: 0.7, ease: EASE }}
      >
        {data.title}
      </motion.h2>
      <div className="timeline">
        {data.entries.map((e, i) => (
          <Entry key={i} entry={e} index={i} />
        ))}
      </div>
    </section>
  )
}
