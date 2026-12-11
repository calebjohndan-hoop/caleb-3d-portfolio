// 作品集数据（双语）。5 大板块 → 点击展开作品详情。
// 纯数据驱动：增删板块 / 作品只改本文件，Works.jsx 仅负责渲染。
//
// 板块字段：
//   id        唯一标识（用于 framer layoutId 共享元素动画）
//   no        编号 '01'…'05'
//   title     板块标题
//   tagline   索引行右侧一句话
//   items[]   扁平作品列表：{ name, meta?, tags?, link? }
//             点击 item 弹出全屏详情，可补充可选媒体/文案字段：
//             { image?, video?, year?, desc? }（缺省时媒体用占位、简介回退 meta/标签）
//   groups[]  分组作品（与 items 二选一）：{ heading, items: string[] }
//   awards[]  奖项 chip（可选）
//   footer    底部技术/备注一行（可选）

export interface WorkListItem {
  name: string
  meta?: string
  tags?: string[]
  link?: string
  slug?: string
}

export interface WorkGroup {
  heading: string
  items: string[]
}

export interface WorkSection {
  id: string
  no: string
  title: string
  tagline: string
  items?: WorkListItem[]
  groups?: WorkGroup[]
  awards?: string[]
  footer?: string
}

export interface WorksLang {
  title: string
  closeLabel: string
  openLabel: string
  hint: string
  awardsLabel: string
  visitLabel: string
  detailPlaceholder: string
  phImageLabel: string
  phButtonLabel: string
  countLabel: (n: number) => string
  sections: WorkSection[]
}

const EN: WorksLang = {
  title: 'Works',
  closeLabel: 'Back',
  openLabel: 'Explore',
  hint: 'Keep scrolling',
  awardsLabel: 'Highlights',
  visitLabel: 'View on GitHub',
  detailPlaceholder: 'Project write-up coming soon.',
  phImageLabel: 'Image / Video',
  phButtonLabel: 'Link button',
  countLabel: (n) => `${n} projects`,
  sections: [
    {
      id: 'ai',
      no: '01',
      title: 'AI & Software',
      tagline: 'Gemini · Python · Streamlit',
      items: [
        {
          name: 'Audio Accessibility Communicator',
          meta: 'Solo',
          tags: ['Python', 'Streamlit', 'Gemini API'],
          link: 'https://github.com/calebjohndan-hoop/Audio-Accessibility-Communicator',
          slug: 'audio-communicator',
        },
        {
          name: 'AI Clinical Note Auditor',
          meta: 'Hackathon',
          tags: ['Gemini API', 'Healthcare AI'],
          slug: 'clinical-note-auditor',
        },
        {
          name: 'Gemini Web Tools',
          meta: 'MIRAI internship',
          tags: ['Streamlit', 'Vercel'],
          slug: 'mirai-tools',
        },
      ],
      footer: 'Python · Streamlit · Gemini API · OpenAI API · Pandas · Git/GitHub',
    },
    {
      id: 'hardware',
      no: '02',
      title: 'Digital Design',
      tagline: 'Verilog · FPGA · C',
      items: [
        {
          name: 'NanoALU-4: 4-bit ALU on FPGA',
          meta: 'Ongoing',
          tags: ['Verilog', 'Tang Nano 9K'],
          slug: 'nanoalu-4',
        },
        {
          name: 'GateSim: Logic Simulator',
          meta: 'CS50x final project',
          tags: ['C', 'Digital Logic'],
          link: 'https://github.com/calebjohndan-hoop/gatesim',
          slug: 'gatesim',
        },
      ],
      footer: 'Verilog · C · Testbench verification · PCB design (KiCad) · ESP32 · Sensor integration',
    },
    {
      id: 'sport',
      no: '03',
      title: 'Track & Field',
      tagline: 'National level · Abu Dhabi',
      items: [
        { name: 'UAE Games 2025', meta: 'Bronze · High Jump', slug: 'uae-games' },
        { name: 'ADEK Cup', meta: '1× Silver · 2× Bronze', slug: 'adek-cup' },
        { name: 'School Sports Meet', meta: '3× Champion', tags: ['100m', 'High Jump', 'Long Jump'], slug: 'sports-meet' },
      ],
    },
    {
      id: 'hack',
      no: '04',
      title: 'Competitions',
      tagline: 'Solo hackathons',
      items: [
        {
          name: 'HackerRank Orchestrate 2026',
          meta: 'Rank 162 / 3,062',
          tags: ['Solo', 'AI agent'],
          slug: 'hackerrank-orchestrate',
        },
        { name: 'AI x Healthcare Hackathon', meta: 'Solo entry', slug: 'clinical-note-auditor' },
      ],
    },
  ],
}

export const WORKS: Record<'zh' | 'en', WorksLang> = { en: EN, zh: EN }

// Section covers (left column of each card), generated from my own sticker artwork. Files live in public/works/covers/.
export const SECTION_COVERS: Record<string, string> = {
  ai: `${import.meta.env.BASE_URL}works/covers/ai.jpg`,
  hardware: `${import.meta.env.BASE_URL}works/covers/hardware.jpg`,
  sport: `${import.meta.env.BASE_URL}works/covers/sport.jpg`,
  hack: `${import.meta.env.BASE_URL}works/covers/hack.jpg`,
}

// 统计一个板块的作品数（items 或 groups 求和），用于索引行 hover 显示
export function sectionCount(section: WorkSection): number {
  if (section.items) return section.items.length
  if (section.groups) return section.groups.reduce((n, g) => n + g.items.length, 0)
  return 0
}
