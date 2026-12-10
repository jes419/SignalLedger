import { useEffect, useState } from 'react'
import type { LucideIcon } from 'lucide-react'
import {
  Activity,
  AlertTriangle,
  Bot,
  CheckCircle2,
  ChevronRight,
  CircleDot,
  Clock3,
  Database,
  FileSearch,
  Gauge,
  LayoutDashboard,
  LoaderCircle,
  RefreshCw,
  Search,
  ShieldCheck,
  Sparkles,
  Wallet,
  Waves,
  XCircle,
  TrendingUp,
} from 'lucide-react'
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'

const DEFAULT_TOKEN_ADDRESS =
  'So11111111111111111111111111111111111111112'

type EvidenceItem = {
  evidence_id: string
  label: string
  value: string
  source: string
}

type Finding = {
  category: string
  severity: 'info' | 'low' | 'medium' | 'high'
  title: string
  explanation: string
  evidence: EvidenceItem[]
}

type AnalysisReport = {
  token_address: string
  generated_at: string
  model: string
  overall_assessment:
    | 'healthy'
    | 'review_required'
    | 'insufficient_evidence'
  summary: string
  findings: Finding[]
  limitations: string[]
  evidence_catalog: EvidenceItem[]
  scope: string
}

type Observation = {
  id: number
  token_address: string
  source: string
  price_usd: string
  observed_at: string
  source_timestamp: string | null
  dex_id: string | null
  pair_address: string | null
  liquidity_usd: string | null
  quote_symbol: string | null
}

type ChartPoint = {
  timestamp: number
  label: string
  coingecko: number | null
  dex: number | null
}

type PriceStats = {
  highest: number
  lowest: number
  latest: number
  count: number
}

type HistoricalRange = 'ALL' | '1H' | '6H' | '24H' | '7D'

type StatCardProps = {
  label: string
  value: string
  description: string
  icon: LucideIcon
  accent: string
}

type ApiError = {
  detail?: string
}

type BackendHealth = {
  status: string
  service: string
}

type ApiStatus = 'checking' | 'online' | 'offline'

const HISTORICAL_RANGES: HistoricalRange[] = [
  'ALL',
  '1H',
  '6H',
  '24H',
  '7D',
]

const RANGE_DURATIONS: Record<HistoricalRange, number | null> = {
  ALL: null,
  '1H': 60 * 60 * 1000,
  '6H': 6 * 60 * 60 * 1000,
  '24H': 24 * 60 * 60 * 1000,
  '7D': 7 * 24 * 60 * 60 * 1000,
}

function StatCard({
  label,
  value,
  description,
  icon: Icon,
  accent,
}: StatCardProps) {
  return (
    <div className="rounded-2xl border border-white/[0.07] bg-[#111A2B] p-5 transition hover:border-white/15">
      <div className="flex items-center justify-between">
        <p className="text-sm font-medium text-slate-400">{label}</p>
        <div className={`rounded-xl p-2.5 ${accent}`}>
          <Icon size={19} />
        </div>
      </div>
      <p className="mt-5 text-2xl font-semibold tracking-tight text-white">
        {value}
      </p>
      <p className="mt-1 text-xs text-slate-500">{description}</p>
    </div>
  )
}

function formatCurrency(value: number | null) {
  if (value === null || !Number.isFinite(value)) return '—'

  return new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency: 'USD',
    maximumFractionDigits: 4,
  }).format(value)
}

function formatNumber(value: number | null, digits = 2) {
  if (value === null || !Number.isFinite(value)) return '—'
  return value.toFixed(digits)
}

function getEvidenceValue(
  report: AnalysisReport | null,
  evidenceId: string,
) {
  return (
    report?.evidence_catalog.find(
      (item) => item.evidence_id === evidenceId,
    )?.value ?? null
  )
}

function getEvidenceNumber(
  report: AnalysisReport | null,
  evidenceId: string,
) {
  const value = getEvidenceValue(report, evidenceId)
  if (value === null) return null

  const parsed = Number(value)
  return Number.isFinite(parsed) ? parsed : null
}

function getLatestObservationPrice(
  observations: Observation[],
  sourceName: string,
) {
  const matching = observations
    .filter((item) =>
      item.source.toLowerCase().includes(sourceName.toLowerCase()),
    )
    .sort(
      (a, b) =>
        new Date(b.observed_at).getTime() -
        new Date(a.observed_at).getTime(),
    )

  if (matching.length === 0) return null

  const value = Number(matching[0].price_usd)
  return Number.isFinite(value) ? value : null
}

function formatChartLabel(timestamp: number) {
  return new Date(timestamp).toLocaleString([], {
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
}

function buildHistoricalChartData(
  observations: Observation[],
  showCoinGecko: boolean,
  showDexScreener: boolean,
): ChartPoint[] {
  const sorted = [...observations].sort(
    (a, b) =>
      new Date(a.observed_at).getTime() -
      new Date(b.observed_at).getTime(),
  )

  const points: ChartPoint[] = []

  for (const observation of sorted) {
    const timestamp = new Date(observation.observed_at).getTime()
    const price = Number(observation.price_usd)
    const source = observation.source.toLowerCase()

    if (!Number.isFinite(timestamp) || !Number.isFinite(price)) {
      continue
    }

    const isCoinGecko =
      showCoinGecko && source.includes('coingecko')
    const isDexScreener =
      showDexScreener && source.includes('dexscreener')

    if (!isCoinGecko && !isDexScreener) continue

    let matchingPoint: ChartPoint | undefined

    for (let index = points.length - 1; index >= 0; index--) {
      const candidate = points[index]
      const timeDifference = timestamp - candidate.timestamp

      if (timeDifference > 5000) break

      if (
        isCoinGecko &&
        candidate.coingecko === null &&
        candidate.dex !== null
      ) {
        matchingPoint = candidate
        break
      }

      if (
        isDexScreener &&
        candidate.dex === null &&
        candidate.coingecko !== null
      ) {
        matchingPoint = candidate
        break
      }
    }

    if (matchingPoint) {
      if (isCoinGecko) {
        matchingPoint.coingecko = price
      } else {
        matchingPoint.dex = price
      }

      matchingPoint.timestamp = Math.max(
        matchingPoint.timestamp,
        timestamp,
      )
      matchingPoint.label = formatChartLabel(matchingPoint.timestamp)
    } else {
      points.push({
        timestamp,
        label: formatChartLabel(timestamp),
        coingecko: isCoinGecko ? price : null,
        dex: isDexScreener ? price : null,
      })
    }
  }

  return points.sort((a, b) => a.timestamp - b.timestamp)
}

function getPriceStats(
  observations: Observation[],
  sourceName: string,
): PriceStats | null {
  const records = observations
    .filter((item) =>
      item.source.toLowerCase().includes(sourceName.toLowerCase()),
    )
    .map((item) => ({
      timestamp: new Date(item.observed_at).getTime(),
      price: Number(item.price_usd),
    }))
    .filter(
      (item) =>
        Number.isFinite(item.timestamp) &&
        Number.isFinite(item.price),
    )
    .sort((a, b) => a.timestamp - b.timestamp)

  if (records.length === 0) return null

  const prices = records.map((item) => item.price)

  return {
    highest: Math.max(...prices),
    lowest: Math.min(...prices),
    latest: records[records.length - 1].price,
    count: records.length,
  }
}

function getAssessmentLabel(assessment: string) {
  if (assessment === 'healthy') return 'Healthy'
  if (assessment === 'review_required') return 'Review Required'
  if (assessment === 'insufficient_evidence') {
    return 'Insufficient Evidence'
  }
  return assessment
}

function getFindingColor(severity: string) {
  if (severity === 'high') {
    return 'border-red-500/20 bg-red-500/10 text-red-400'
  }
  if (severity === 'medium') {
    return 'border-amber-500/20 bg-amber-500/10 text-amber-400'
  }
  if (severity === 'low') {
    return 'border-blue-500/20 bg-blue-500/10 text-blue-400'
  }
  return 'border-emerald-500/20 bg-emerald-500/10 text-emerald-400'
}

function getFindingIcon(category: string) {
  if (category === 'price_discrepancy') return TrendingUp
  if (category === 'monitoring_gap') return Clock3
  if (category === 'source_freshness') return Activity
  if (category === 'data_quality') return AlertTriangle
  return ShieldCheck
}

async function fetchApiData<T>(url: string): Promise<T> {
  const apiBaseUrl = (import.meta.env.VITE_API_BASE_URL ?? '').replace(/\/+$/, '')
  const requestUrl = /^https?:\/\//i.test(url) ? url : `${apiBaseUrl}${url}`

  const response = await fetch(requestUrl, {
    method: 'GET',
    headers: {
      Accept: 'application/json',
    },
  })

  const responseText = await response.text()
  let result: unknown

  try {
    result = JSON.parse(responseText)
  } catch {
    throw new Error(
      `API returned an invalid response with status ${response.status}.`,
    )
  }

  if (!response.ok) {
    const apiError = result as ApiError
    throw new Error(
      apiError.detail ??
        `API request failed with status ${response.status}.`,
    )
  }

  return result as T
}

function SourceStatistics({
  title,
  stats,
  accent,
}: {
  title: string
  stats: PriceStats | null
  accent: string
}) {
  return (
    <div className="rounded-xl border border-white/[0.06] bg-[#0B1220] p-3">
      <div className="flex items-center justify-between gap-2">
        <p className="text-xs font-semibold text-slate-200">{title}</p>
        <span className={`h-2 w-2 rounded-full ${accent}`} />
      </div>
      <div className="mt-3 grid grid-cols-3 gap-2">
        <div>
          <p className="text-[10px] text-slate-500">High</p>
          <p className="mt-1 text-xs font-semibold text-slate-200">
            {formatCurrency(stats?.highest ?? null)}
          </p>
        </div>
        <div>
          <p className="text-[10px] text-slate-500">Low</p>
          <p className="mt-1 text-xs font-semibold text-slate-200">
            {formatCurrency(stats?.lowest ?? null)}
          </p>
        </div>
        <div>
          <p className="text-[10px] text-slate-500">Latest</p>
          <p className="mt-1 text-xs font-semibold text-slate-200">
            {formatCurrency(stats?.latest ?? null)}
          </p>
        </div>
      </div>
      <p className="mt-2 text-[10px] text-slate-600">
        {stats?.count ?? 0} observations in selected range
      </p>
    </div>
  )
}

function App() {
  const [tokenAddress, setTokenAddress] = useState(
    DEFAULT_TOKEN_ADDRESS,
  )
  const [report, setReport] = useState<AnalysisReport | null>(null)
  const [observations, setObservations] = useState<Observation[]>([])
  const [selectedFinding, setSelectedFinding] = useState<string | null>(
    null,
  )
  const [loading, setLoading] = useState(false)
  const [historyLoading, setHistoryLoading] = useState(true)
  const [apiStatus, setApiStatus] = useState<ApiStatus>('checking')
  const [error, setError] = useState<string | null>(null)
  const [historyError, setHistoryError] = useState<string | null>(null)
  const [historyRange, setHistoryRange] = useState<HistoricalRange>('ALL')
  const [showCoinGecko, setShowCoinGecko] = useState(true)
  const [showDexScreener, setShowDexScreener] = useState(true)

  useEffect(() => {
    let active = true

    async function checkBackendHealth() {
      try {
        const result = await fetchApiData<BackendHealth>('/health')
        if (active) {
          setApiStatus(result.status === 'ok' ? 'online' : 'offline')
        }
      } catch {
        if (active) setApiStatus('offline')
      }
    }

    async function loadInitialHistory() {
      setHistoryLoading(true)
      setHistoryError(null)

      try {
        const records = await fetchApiData<Observation[]>(
          `/api/v1/solana/tokens/${encodeURIComponent(DEFAULT_TOKEN_ADDRESS)}/observations?limit=100`,
        )
        if (active) setObservations(records)
      } catch (err) {
        if (active) {
          setHistoryError(
            err instanceof Error
              ? err.message
              : 'Unable to load historical observations.',
          )
        }
      } finally {
        if (active) setHistoryLoading(false)
      }
    }

    void checkBackendHealth()
    void loadInitialHistory()

    const healthInterval = window.setInterval(() => {
      void checkBackendHealth()
    }, 30000)

    return () => {
      active = false
      window.clearInterval(healthInterval)
    }
  }, [])

  const coingeckoPrice =
    getEvidenceNumber(report, 'coingecko_price_usd') ??
    getLatestObservationPrice(observations, 'coingecko')

  const dexPrice =
    getEvidenceNumber(report, 'dex_price_usd') ??
    getLatestObservationPrice(observations, 'dexscreener')

  const priceDifference = getEvidenceNumber(
    report,
    'price_difference_percentage',
  )

  const historicalCount =
    observations.length > 0
      ? observations.length
      : getEvidenceNumber(report, 'total_historical_observations')

  const latestHistoricalTimestamp = observations.reduce(
    (latest, item) => {
      const timestamp = new Date(item.observed_at).getTime()
      return Number.isFinite(timestamp) ? Math.max(latest, timestamp) : latest
    },
    0,
  )

  const selectedDuration = RANGE_DURATIONS[historyRange]
  const rangeStart =
    selectedDuration === null
      ? Number.NEGATIVE_INFINITY
      : latestHistoricalTimestamp - selectedDuration

  const filteredObservations = observations.filter((item) => {
    const timestamp = new Date(item.observed_at).getTime()
    return Number.isFinite(timestamp) && timestamp >= rangeStart
  })

  const chartData = buildHistoricalChartData(
    filteredObservations,
    showCoinGecko,
    showDexScreener,
  )

  const coingeckoStats = getPriceStats(
    filteredObservations,
    'coingecko',
  )
  const dexStats = getPriceStats(
    filteredObservations,
    'dexscreener',
  )

  const activeFinding =
    report?.findings.find(
      (finding) => finding.category === selectedFinding,
    ) ?? report?.findings[0]

  const assessment = report?.overall_assessment
  const freshness = getEvidenceValue(report, 'coingecko_freshness_status')

  async function loadHistoricalObservations(address: string) {
    setHistoryLoading(true)
    setHistoryError(null)

    try {
      const records = await fetchApiData<Observation[]>(
        `/api/v1/solana/tokens/${encodeURIComponent(address)}/observations?limit=100`,
      )
      setObservations(records)
    } catch (err) {
      setHistoryError(
        err instanceof Error
          ? err.message
          : 'Unable to load historical observations.',
      )
    } finally {
      setHistoryLoading(false)
    }
  }

  async function refreshHistory() {
    const address = tokenAddress.trim()
    if (!address) {
      setHistoryError('Please enter a Solana token mint address.')
      return
    }

    await loadHistoricalObservations(address)
  }

  async function runAnalysis() {
    const address = tokenAddress.trim()

    if (!address) {
      setError('Please enter a Solana token mint address.')
      return
    }

    setLoading(true)
    setError(null)
    setHistoryError(null)

    try {
      const encodedAddress = encodeURIComponent(address)
      const analysisResult = await fetchApiData<AnalysisReport>(
        `/api/v1/solana/tokens/${encodedAddress}/ai-analysis?limit=100&expected_interval_seconds=120`,
      )

      setReport(analysisResult)
      setSelectedFinding(
        analysisResult.findings?.[0]?.category ?? null,
      )

      await loadHistoricalObservations(address)
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Unable to connect to SignalLedger API.',
      )
    } finally {
      setLoading(false)
    }
  }

  const statusColor =
    apiStatus === 'online'
      ? 'bg-emerald-400'
      : apiStatus === 'offline'
        ? 'bg-red-400'
        : 'bg-amber-400'

  const statusTextColor =
    apiStatus === 'online'
      ? 'text-emerald-300'
      : apiStatus === 'offline'
        ? 'text-red-300'
        : 'text-amber-300'

  const statusLabel =
    apiStatus === 'online'
      ? 'API Connected'
      : apiStatus === 'offline'
        ? 'API Offline'
        : 'Checking API'

  return (
    <div className="min-h-screen bg-[#080D18] text-slate-100">
      <div className="flex min-h-screen">
        <aside className="hidden w-[250px] shrink-0 flex-col border-r border-white/[0.06] bg-[#0B1220] px-5 py-7 lg:flex">
          <div className="flex items-center gap-3 px-2">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-cyan-400/10 text-cyan-400">
              <Activity size={23} />
            </div>
            <div>
              <h1 className="text-lg font-bold tracking-tight text-white">
                SignalLedger
              </h1>
              <p className="text-[10px] font-semibold uppercase tracking-[0.2em] text-slate-500">
                Intelligence Platform
              </p>
            </div>
          </div>

          <div className="mt-11">
            <p className="px-3 text-[10px] font-bold uppercase tracking-[0.18em] text-slate-600">
              Workspace
            </p>
            <nav className="mt-4 space-y-1">
              <a
                href="#overview"
                className="flex items-center gap-3 rounded-xl bg-cyan-400/10 px-3 py-3 text-sm font-semibold text-cyan-300"
              >
                <LayoutDashboard size={18} />
                Overview
              </a>
              <a
                href="#market-data"
                className="flex items-center gap-3 rounded-xl px-3 py-3 text-sm text-slate-400 transition hover:bg-white/5 hover:text-white"
              >
                <Waves size={18} />
                Market Data
              </a>
              <a
                href="#ai-findings"
                className="flex items-center gap-3 rounded-xl px-3 py-3 text-sm text-slate-400 transition hover:bg-white/5 hover:text-white"
              >
                <Bot size={18} />
                AI Analysis
              </a>
              <a
                href="#evidence"
                className="flex items-center gap-3 rounded-xl px-3 py-3 text-sm text-slate-400 transition hover:bg-white/5 hover:text-white"
              >
                <FileSearch size={18} />
                Evidence Ledger
              </a>
            </nav>
          </div>

          <div className="mt-auto rounded-2xl border border-cyan-400/10 bg-cyan-400/[0.04] p-4">
            <div className="flex items-center gap-2 text-cyan-300">
              <CircleDot size={13} />
              <span className="text-xs font-semibold">System Status</span>
            </div>
            <p className="mt-3 text-sm font-semibold text-white">
              Backend API
            </p>
            <p className="mt-1 text-xs text-slate-500">
              FastAPI health monitoring
            </p>
            <div className="mt-4 flex items-center gap-2 text-xs">
              <span className={`h-2 w-2 rounded-full ${statusColor}`} />
              <span className={
                apiStatus === 'online'
                  ? 'text-emerald-400'
                  : apiStatus === 'offline'
                    ? 'text-red-400'
                    : 'text-amber-400'
              }>
                {apiStatus === 'online'
                  ? 'Backend reachable'
                  : apiStatus === 'offline'
                    ? 'Backend unavailable'
                    : 'Checking backend'}
              </span>
            </div>
            <p className="mt-3 text-[10px] text-slate-600">
              AI model: openai/gpt-oss-20b
            </p>
          </div>

          <div className="mt-5 border-t border-white/[0.06] pt-5">
            <p className="text-xs text-slate-600">SignalLedger v0.1.0</p>
            <p className="mt-1 text-[10px] text-slate-700">
              Solana Market Data Integrity
            </p>
          </div>
        </aside>

        <main className="min-w-0 flex-1">
          <header className="sticky top-0 z-20 flex flex-wrap items-center justify-between gap-4 border-b border-white/[0.06] bg-[#080D18]/90 px-5 py-4 backdrop-blur-xl sm:px-8">
            <div>
              <div className="flex items-center gap-2 text-xs text-slate-500">
                <span>Workspace</span>
                <ChevronRight size={13} />
                <span className="text-slate-300">Overview</span>
              </div>
              <h2 className="mt-1 text-lg font-semibold text-white">
                Market Intelligence Dashboard
              </h2>
            </div>

            <div className="flex items-center gap-3">
              <div className={`hidden items-center gap-2 rounded-full border px-3 py-2 sm:flex ${
                apiStatus === 'online'
                  ? 'border-emerald-400/15 bg-emerald-400/[0.06]'
                  : apiStatus === 'offline'
                    ? 'border-red-400/20 bg-red-400/[0.06]'
                    : 'border-amber-400/20 bg-amber-400/[0.06]'
              }`}>
                <span className={`h-2 w-2 rounded-full ${statusColor}`} />
                <span className={`text-xs font-medium ${statusTextColor}`}>
                  {statusLabel}
                </span>
              </div>
              <div className="flex h-9 w-9 items-center justify-center rounded-xl border border-white/10 bg-[#111A2B] text-slate-400">
                <ShieldCheck size={18} />
              </div>
            </div>
          </header>

          <div className="mx-auto max-w-[1500px] space-y-7 px-5 py-8 sm:px-8">
            <section
              id="overview"
              className="flex flex-col justify-between gap-5 xl:flex-row xl:items-end"
            >
              <div>
                <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.18em] text-cyan-400">
                  <Sparkles size={15} />
                  Solana Intelligence
                </div>
                <h1 className="mt-3 text-3xl font-bold tracking-tight text-white sm:text-4xl">
                  Market Data Integrity
                </h1>
                <p className="mt-2 max-w-2xl text-sm leading-6 text-slate-400">
                  Cross-source price verification, historical monitoring,
                  and evidence-grounded AI analysis.
                </p>
              </div>

              <div className="flex flex-col gap-3 sm:flex-row">
                <div className="flex min-w-0 items-center gap-2 rounded-xl border border-white/10 bg-[#111A2B] px-3 py-2.5 sm:min-w-[360px]">
                  <Search size={16} className="shrink-0 text-slate-500" />
                  <input
                    value={tokenAddress}
                    onChange={(event) => setTokenAddress(event.target.value)}
                    placeholder="Enter Solana token mint address"
                    className="min-w-0 flex-1 bg-transparent text-xs text-slate-200 outline-none placeholder:text-slate-600"
                  />
                </div>
                <button
                  onClick={runAnalysis}
                  disabled={loading || apiStatus !== 'online'}
                  className="flex items-center justify-center gap-2 rounded-xl bg-cyan-400 px-5 py-3 text-sm font-bold text-slate-950 transition hover:bg-cyan-300 disabled:cursor-not-allowed disabled:opacity-60"
                >
                  {loading ? (
                    <LoaderCircle size={17} className="animate-spin" />
                  ) : (
                    <RefreshCw size={16} />
                  )}
                  {loading ? 'Analyzing...' : 'Run AI Analysis'}
                </button>
              </div>
            </section>

            {error && (
              <div className="flex items-start gap-3 rounded-xl border border-red-500/20 bg-red-500/10 p-4 text-sm text-red-300">
                <XCircle size={18} className="mt-0.5 shrink-0" />
                <div>
                  <p className="font-semibold">Analysis request failed</p>
                  <p className="mt-1 text-red-300/80">{error}</p>
                </div>
              </div>
            )}

            {historyError && (
              <div className="flex items-start gap-3 rounded-xl border border-amber-500/20 bg-amber-500/10 p-4 text-sm text-amber-300">
                <AlertTriangle size={18} className="mt-0.5 shrink-0" />
                <div>
                  <p className="font-semibold">Historical data unavailable</p>
                  <p className="mt-1 text-amber-200/80">{historyError}</p>
                </div>
              </div>
            )}

            <section className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
              <StatCard
                label="CoinGecko Price"
                value={formatCurrency(coingeckoPrice)}
                description="Latest recorded on-chain market data"
                icon={Wallet}
                accent="bg-blue-400/10 text-blue-400"
              />
              <StatCard
                label="DEX Price"
                value={formatCurrency(dexPrice)}
                description="Latest recorded DEX pool price"
                icon={Waves}
                accent="bg-violet-400/10 text-violet-400"
              />
              <StatCard
                label="Price Difference"
                value={
                  priceDifference === null
                    ? '—'
                    : `${formatNumber(priceDifference, 4)}%`
                }
                description="Cross-source comparison from latest AI report"
                icon={TrendingUp}
                accent="bg-amber-400/10 text-amber-400"
              />
              <StatCard
                label="Historical Observations"
                value={
                  historicalCount === null
                    ? '—'
                    : Math.round(historicalCount).toString()
                }
                description="Retrieved from SQLite"
                icon={Database}
                accent="bg-emerald-400/10 text-emerald-400"
              />
            </section>

            <section className="grid gap-5 xl:grid-cols-[1.55fr_1fr]">
              <div
                id="market-data"
                className="rounded-2xl border border-white/[0.07] bg-[#111A2B] p-5 sm:p-6"
              >
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <h3 className="font-semibold text-white">
                      Historical Price Comparison
                    </h3>
                    <p className="mt-1 text-xs text-slate-500">
                      Historical CoinGecko and DexScreener observations
                    </p>
                  </div>
                  <button
                    onClick={refreshHistory}
                    disabled={historyLoading || apiStatus !== 'online'}
                    className="flex items-center gap-2 rounded-lg border border-white/10 bg-[#0B1220] px-3 py-2 text-xs font-semibold text-slate-300 transition hover:border-cyan-400/30 hover:text-cyan-300 disabled:cursor-not-allowed disabled:opacity-50"
                  >
                    {historyLoading ? (
                      <LoaderCircle size={14} className="animate-spin" />
                    ) : (
                      <RefreshCw size={14} />
                    )}
                    Refresh History
                  </button>
                </div>

                <div className="mt-5 flex flex-wrap items-center justify-between gap-3">
                  <div className="flex flex-wrap gap-1 rounded-xl border border-white/[0.06] bg-[#0B1220] p-1">
                    {HISTORICAL_RANGES.map((range) => (
                      <button
                        key={range}
                        onClick={() => setHistoryRange(range)}
                        aria-pressed={historyRange === range}
                        className={`rounded-lg px-3 py-2 text-xs font-semibold transition ${
                          historyRange === range
                            ? 'bg-cyan-400 text-slate-950'
                            : 'text-slate-400 hover:bg-white/5 hover:text-white'
                        }`}
                      >
                        {range}
                      </button>
                    ))}
                  </div>

                  <div className="flex flex-wrap items-center gap-2">
                    <button
                      onClick={() => setShowCoinGecko((value) => !value)}
                      aria-pressed={showCoinGecko}
                      className={`flex items-center gap-2 rounded-lg border px-3 py-2 text-xs font-medium transition ${
                        showCoinGecko
                          ? 'border-cyan-400/25 bg-cyan-400/[0.08] text-cyan-300'
                          : 'border-white/10 text-slate-500'
                      }`}
                    >
                      <span className={`h-2 w-2 rounded-full ${showCoinGecko ? 'bg-cyan-400' : 'bg-slate-600'}`} />
                      CoinGecko
                    </button>
                    <button
                      onClick={() => setShowDexScreener((value) => !value)}
                      aria-pressed={showDexScreener}
                      className={`flex items-center gap-2 rounded-lg border px-3 py-2 text-xs font-medium transition ${
                        showDexScreener
                          ? 'border-violet-400/25 bg-violet-400/[0.08] text-violet-300'
                          : 'border-white/10 text-slate-500'
                      }`}
                    >
                      <span className={`h-2 w-2 rounded-full ${showDexScreener ? 'bg-violet-400' : 'bg-slate-600'}`} />
                      DexScreener
                    </button>
                  </div>
                </div>

                <div className="mt-5 grid gap-3 sm:grid-cols-2">
                  <SourceStatistics
                    title="CoinGecko statistics"
                    stats={coingeckoStats}
                    accent="bg-cyan-400"
                  />
                  <SourceStatistics
                    title="DexScreener statistics"
                    stats={dexStats}
                    accent="bg-violet-400"
                  />
                </div>

                <div className="mt-5 h-[310px] w-full">
                  {historyLoading ? (
                    <div className="flex h-full flex-col items-center justify-center rounded-xl border border-dashed border-white/10 text-center">
                      <LoaderCircle size={30} className="animate-spin text-cyan-400" />
                      <p className="mt-3 text-sm font-medium text-slate-300">
                        Loading historical observations
                      </p>
                      <p className="mt-1 text-xs text-slate-500">
                        Retrieving stored records from SQLite.
                      </p>
                    </div>
                  ) : !showCoinGecko && !showDexScreener ? (
                    <div className="flex h-full flex-col items-center justify-center rounded-xl border border-dashed border-white/10 text-center">
                      <Waves size={30} className="text-slate-600" />
                      <p className="mt-3 text-sm font-medium text-slate-300">
                        Both sources are hidden
                      </p>
                      <p className="mt-1 text-xs text-slate-500">
                        Enable at least one source to display the chart.
                      </p>
                    </div>
                  ) : chartData.length > 0 ? (
                    <ResponsiveContainer width="100%" height="100%">
                      <LineChart
                        data={chartData}
                        margin={{ top: 10, right: 12, left: 0, bottom: 8 }}
                      >
                        <CartesianGrid
                          stroke="#263247"
                          strokeDasharray="4 5"
                          vertical={false}
                        />
                        <XAxis
                          dataKey="label"
                          tick={{ fill: '#64748b', fontSize: 11 }}
                          axisLine={false}
                          tickLine={false}
                          minTickGap={35}
                        />
                        <YAxis
                          domain={['auto', 'auto']}
                          tick={{ fill: '#64748b', fontSize: 11 }}
                          axisLine={false}
                          tickLine={false}
                          tickFormatter={(value: number) => `$${value.toFixed(2)}`}
                          width={65}
                        />
                        <Tooltip
                          contentStyle={{
                            background: '#0B1220',
                            border: '1px solid #263247',
                            borderRadius: '12px',
                            color: '#e2e8f0',
                            fontSize: '12px',
                          }}
                          formatter={(value) => formatCurrency(Number(value))}
                          labelFormatter={(label) => String(label)}
                        />
                        {showCoinGecko && (
                          <Line
                            type="monotone"
                            dataKey="coingecko"
                            name="CoinGecko"
                            stroke="#22D3EE"
                            strokeWidth={2.5}
                            dot={{ r: 3, fill: '#22D3EE' }}
                            activeDot={{ r: 6 }}
                            connectNulls
                          />
                        )}
                        {showDexScreener && (
                          <Line
                            type="monotone"
                            dataKey="dex"
                            name="DexScreener"
                            stroke="#A78BFA"
                            strokeWidth={2.5}
                            dot={{ r: 3, fill: '#A78BFA' }}
                            activeDot={{ r: 6 }}
                            connectNulls
                          />
                        )}
                      </LineChart>
                    </ResponsiveContainer>
                  ) : (
                    <div className="flex h-full flex-col items-center justify-center rounded-xl border border-dashed border-white/10 text-center">
                      <Activity size={30} className="text-slate-600" />
                      <p className="mt-3 text-sm font-medium text-slate-300">
                        No observations in this range
                      </p>
                      <p className="mt-1 text-xs text-slate-500">
                        Choose another time range or refresh history.
                      </p>
                    </div>
                  )}
                </div>

                <div className="mt-3 flex flex-wrap items-center justify-between gap-2 text-[11px] text-slate-600">
                  <span>
                    {chartData.length} paired or available chart points · {filteredObservations.length} observations in range
                  </span>
                  <span>
                    Range is anchored to the latest recorded observation.
                  </span>
                </div>
                <p className="mt-2 text-[11px] text-slate-600">
                  Historical request snapshots, not a continuous price feed.
                </p>
              </div>

              <div className="rounded-2xl border border-white/[0.07] bg-[#111A2B] p-5 sm:p-6">
                <div className="flex items-center justify-between">
                  <div>
                    <h3 className="font-semibold text-white">
                      Integrity Overview
                    </h3>
                    <p className="mt-1 text-xs text-slate-500">
                      Current analysis assessment
                    </p>
                  </div>
                  <Gauge size={21} className="text-cyan-400" />
                </div>

                <div className="mt-7 rounded-xl border border-white/[0.06] bg-[#0B1220] p-5">
                  <div className="flex items-center justify-center">
                    {assessment === 'healthy' ? (
                      <CheckCircle2 size={43} className="text-emerald-400" />
                    ) : assessment === 'review_required' ? (
                      <AlertTriangle size={43} className="text-amber-400" />
                    ) : assessment === 'insufficient_evidence' ? (
                      <FileSearch size={43} className="text-blue-400" />
                    ) : (
                      <ShieldCheck size={43} className="text-slate-600" />
                    )}
                  </div>
                  <p className="mt-4 text-center text-lg font-bold text-white">
                    {assessment ? getAssessmentLabel(assessment) : 'Awaiting Analysis'}
                  </p>
                  <p className="mt-2 text-center text-xs leading-5 text-slate-500">
                    {report?.summary ??
                      'Run an AI analysis to inspect market data integrity.'}
                  </p>
                </div>

                <div className="mt-5 space-y-4">
                  <div className="flex items-center justify-between text-sm">
                    <span className="text-slate-400">CoinGecko freshness</span>
                    <span className="font-medium text-amber-400">{freshness ?? '—'}</span>
                  </div>
                  <div className="flex items-center justify-between text-sm">
                    <span className="text-slate-400">Total findings</span>
                    <span className="font-semibold text-white">
                      {report?.findings.length ?? '—'}
                    </span>
                  </div>
                  <div className="flex items-center justify-between text-sm">
                    <span className="text-slate-400">AI model</span>
                    <span className="font-medium text-violet-300">
                      {report?.model ?? 'openai/gpt-oss-20b'}
                    </span>
                  </div>
                </div>
              </div>
            </section>

            <section
              id="ai-findings"
              className="grid gap-5 xl:grid-cols-[1.1fr_0.9fr]"
            >
              <div className="rounded-2xl border border-white/[0.07] bg-[#111A2B] p-5 sm:p-6">
                <div className="flex items-center justify-between">
                  <div>
                    <div className="flex items-center gap-2">
                      <Bot size={19} className="text-violet-400" />
                      <h3 className="font-semibold text-white">
                        AI Integrity Findings
                      </h3>
                    </div>
                    <p className="mt-1 text-xs text-slate-500">
                      Evidence-grounded findings from openai/gpt-oss-20b
                    </p>
                  </div>
                  <span className="rounded-lg border border-white/10 px-2.5 py-1 text-xs text-slate-400">
                    {report ? report.findings.length : 0} findings
                  </span>
                </div>

                <div className="mt-5 space-y-3">
                  {report?.findings.map((finding) => {
                    const Icon = getFindingIcon(finding.category)
                    const selected = selectedFinding === finding.category

                    return (
                      <button
                        key={finding.category}
                        onClick={() => setSelectedFinding(finding.category)}
                        className={`w-full rounded-xl border p-4 text-left transition ${
                          selected
                            ? 'border-cyan-400/30 bg-cyan-400/[0.06]'
                            : 'border-white/[0.06] bg-[#0B1220] hover:border-white/15'
                        }`}
                      >
                        <div className="flex items-start gap-3">
                          <div className="rounded-lg bg-white/5 p-2 text-slate-300">
                            <Icon size={18} />
                          </div>
                          <div className="min-w-0 flex-1">
                            <div className="flex flex-wrap items-center justify-between gap-2">
                              <p className="text-sm font-semibold text-white">
                                {finding.title}
                              </p>
                              <span className={`rounded-full border px-2.5 py-1 text-[10px] font-bold uppercase ${getFindingColor(finding.severity)}`}>
                                {finding.severity}
                              </span>
                            </div>
                            <p className="mt-2 text-xs leading-5 text-slate-400">
                              {finding.explanation}
                            </p>
                            <div className="mt-3 flex items-center justify-between text-[11px] text-slate-500">
                              <span>
                                {finding.evidence.length} evidence references
                              </span>
                              <span className="flex items-center gap-1 text-cyan-400">
                                Inspect evidence
                                <ChevronRight size={13} />
                              </span>
                            </div>
                          </div>
                        </div>
                      </button>
                    )
                  })}

                  {!report && (
                    <div className="rounded-xl border border-dashed border-white/10 p-8 text-center">
                      <Bot size={30} className="mx-auto text-slate-600" />
                      <p className="mt-3 text-sm font-medium text-slate-300">
                        No AI findings yet
                      </p>
                      <p className="mt-1 text-xs text-slate-500">
                        Run an analysis to generate integrity findings.
                      </p>
                    </div>
                  )}
                </div>
              </div>

              <div
                id="evidence"
                className="rounded-2xl border border-white/[0.07] bg-[#111A2B] p-5 sm:p-6"
              >
                <div className="flex items-center justify-between">
                  <div>
                    <div className="flex items-center gap-2">
                      <FileSearch size={19} className="text-cyan-400" />
                      <h3 className="font-semibold text-white">
                        Evidence Details
                      </h3>
                    </div>
                    <p className="mt-1 text-xs text-slate-500">
                      Verified source values
                    </p>
                  </div>
                  <Database size={19} className="text-slate-500" />
                </div>

                {activeFinding ? (
                  <div className="mt-5 space-y-3">
                    <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                      {activeFinding.category.replaceAll('_', ' ')}
                    </p>
                    {activeFinding.evidence.map((item) => (
                      <div
                        key={item.evidence_id}
                        className="rounded-xl border border-white/[0.06] bg-[#0B1220] p-3"
                      >
                        <p className="text-xs font-semibold text-slate-200">
                          {item.label}
                        </p>
                        <p className="mt-2 break-all font-mono text-sm font-semibold text-cyan-300">
                          {item.value}
                        </p>
                        <div className="mt-2 flex flex-wrap items-center justify-between gap-2">
                          <span className="text-[10px] text-slate-500">
                            {item.source}
                          </span>
                          <span className="rounded bg-emerald-400/10 px-2 py-1 text-[9px] font-semibold text-emerald-400">
                            VERIFIED REFERENCE
                          </span>
                        </div>
                      </div>
                    ))}
                  </div>
                ) : (
                  <div className="mt-5 flex min-h-[250px] flex-col items-center justify-center rounded-xl border border-dashed border-white/10 text-center">
                    <FileSearch size={28} className="text-slate-600" />
                    <p className="mt-3 text-sm text-slate-300">
                      Evidence will appear here
                    </p>
                    <p className="mt-1 text-xs text-slate-500">
                      Select a finding to inspect its source evidence.
                    </p>
                  </div>
                )}
              </div>
            </section>

            {report && (
              <section className="rounded-2xl border border-white/[0.07] bg-[#111A2B] p-5 sm:p-6">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <h3 className="font-semibold text-white">
                      Analysis Metadata
                    </h3>
                    <p className="mt-1 text-xs text-slate-500">
                      Latest generated report
                    </p>
                  </div>
                  <span className="rounded-lg border border-emerald-400/15 bg-emerald-400/[0.06] px-3 py-2 text-xs font-semibold text-emerald-300">
                    Analysis completed
                  </span>
                </div>

                <div className="mt-5 grid gap-4 text-xs sm:grid-cols-2 xl:grid-cols-4">
                  <div>
                    <p className="text-slate-500">Model</p>
                    <p className="mt-1 font-semibold text-slate-200">
                      {report.model}
                    </p>
                  </div>
                  <div>
                    <p className="text-slate-500">Generated at</p>
                    <p className="mt-1 font-semibold text-slate-200">
                      {new Date(report.generated_at).toLocaleString()}
                    </p>
                  </div>
                  <div>
                    <p className="text-slate-500">Evidence records</p>
                    <p className="mt-1 font-semibold text-slate-200">
                      {report.evidence_catalog.length}
                    </p>
                  </div>
                  <div>
                    <p className="text-slate-500">Report scope</p>
                    <p className="mt-1 font-semibold text-slate-200">
                      {report.scope.replaceAll('_', ' ')}
                    </p>
                  </div>
                </div>

                {report.limitations.length > 0 && (
                  <div className="mt-5 rounded-xl border border-amber-400/15 bg-amber-400/[0.04] p-4">
                    <p className="text-xs font-semibold text-amber-300">
                      Analysis limitations
                    </p>
                    {report.limitations.map((limitation, index) => (
                      <p
                        key={index}
                        className="mt-2 text-xs leading-5 text-slate-400"
                      >
                        {limitation}
                      </p>
                    ))}
                  </div>
                )}
              </section>
            )}

            <footer className="flex flex-wrap items-center justify-between gap-3 border-t border-white/[0.06] py-5 text-[11px] text-slate-600">
              <span>
                SignalLedger · Solana Market Data Integrity Platform
              </span>
              <span className="flex items-center gap-2">
                <ShieldCheck size={13} />
                Evidence-grounded analysis · No trading execution
              </span>
            </footer>
          </div>
        </main>
      </div>
    </div>
  )
}

export default App
