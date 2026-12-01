import { FormEvent, ReactNode, useEffect, useState } from "react"
import Markdown from "react-markdown"

type Search = { id: number; keyword: string; channel: string; sort: string; date: string }
type Message = { from: "ai" | "user"; text: string }
type User = { id: number; name: string; email: string }

function MessageContent({ message }: { message: Message }) {
  return (
    <div className="message-content">
      {message.from === "ai" ? (
        <Markdown skipHtml>{message.text}</Markdown>
      ) : (
        <p>{message.text}</p>
      )}
    </div>
  )
}

type ApiVideo = {
  videoId: string
  title: string
  description: string
  channelId: string
  channelTitle: string
  publishedAt: string
  viewCount: number
  likeCount: number
  subscriberCount: number
  duration: string
  thumbnail: { url: string; width?: number; height?: number }
  thumbnailAnalysis: Record<string, unknown>
  transcript?: string | null
  transcriptStatus?: string
  titleDescriptionAnalysis?: Record<string, unknown>
  transcriptAnalysis?: Record<string, unknown>
}

const formatMetric = (value: number) =>
  new Intl.NumberFormat("pt-BR", {
    notation: "compact",
    maximumFractionDigits: 1,
  }).format(value)

function formatDuration(value: string) {
  const match = value.match(/PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?/)
  if (!match) return value || "—"
  const hours = Number(match[1] || 0)
  const minutes = Number(match[2] || 0)
  const seconds = Number(match[3] || 0)
  return hours
    ? `${hours}:${String(minutes).padStart(2, "0")}:${String(seconds).padStart(2, "0")}`
    : `${minutes}:${String(seconds).padStart(2, "0")}`
}

function formatSearchDate(value: string) {
  if (value === "Agora") return value
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value
  return new Intl.DateTimeFormat("pt-BR", {
    dateStyle: "short",
    timeStyle: "short",
  }).format(date)
}

function Icon({ children, size = 20 }: { children: ReactNode; size?: number }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.8"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      {children}
    </svg>
  )
}

function Logo({ compact = false }: { compact?: boolean }) {
  return (
    <div className="logo">
      <span className="logo-mark">
        <svg viewBox="0 0 30 22" aria-hidden="true">
          <path d="M12 5.5 20 11l-8 5.5v-11Z" fill="currentColor" />
          <path
            d="M2 11C2 3 5 1.5 15 1.5S28 3 28 11 25 20.5 15 20.5 2 19 2 11Z"
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
          />
        </svg>
      </span>
      {!compact && (
        <strong>
          Grow<span>Tube</span>
        </strong>
      )}
    </div>
  )
}

function AuthScreen({ onEnter }: { onEnter: (user: User, token: string) => void }) {
  const [signup, setSignup] = useState(false)
  const [name, setName] = useState("")
  const [email, setEmail] = useState("")
  const [password, setPassword] = useState("")
  const [confirm, setConfirm] = useState("")
  const [error, setError] = useState("")
  const [loading, setLoading] = useState(false)

  async function submit(e: FormEvent) {
    e.preventDefault()
    if (signup && password !== confirm)
      return setError("As senhas precisam ser iguais.")
    setError("")
    setLoading(true)
    try {
      const response = await fetch(`/api/auth/${signup ? "register" : "login"}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          ...(signup ? { name: name.trim() } : {}),
          email: email.trim(),
          password,
        }),
      })
      const payload = await response.json()
      if (!response.ok) throw new Error(payload.detail || "Não foi possível entrar.")
      onEnter(payload.user, payload.token)
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : "Erro inesperado.")
    } finally {
      setLoading(false)
    }
  }

  return (
    <main className="auth-shell">
      <section className="auth-visual">
        <div className="auth-glow" />
        <Logo />
        <div className="auth-copy">
          <span className="eyebrow">INTELIGÊNCIA PARA CRIADORES</span>
          <h1>
            Encontre o próximo
            <br />
            <em>grande vídeo.</em>
          </h1>
          <p>
            Descubra oportunidades, analise conteúdos e transforme dados em
            crescimento.
          </p>
        </div>
      </section>

      <section className="auth-panel">
        <div className="auth-mobile-logo">
          <Logo />
        </div>
        <div className="auth-form-wrap">
          <span className="step-label">
            {signup ? "COMECE AGORA" : "BEM-VINDO DE VOLTA"}
          </span>
          <h2>{signup ? "Crie sua conta" : "Acesse sua conta"}</h2>
          <p>
            {signup
              ? "Sua próxima ideia de sucesso começa aqui."
              : "Continue construindo sua audiência."}
          </p>
          <div className="auth-tabs" role="tablist">
            <button
              className={!signup ? "active" : ""}
              onClick={() => {
                setSignup(false)
                setError("")
              }}
            >
              Entrar
            </button>
            <button
              className={signup ? "active" : ""}
              onClick={() => {
                setSignup(true)
                setError("")
              }}
            >
              Criar conta
            </button>
          </div>
          <form onSubmit={submit}>
            <label className={signup ? "" : "signup-only-field"}>
              Nome do usuário
              <span className="field">
                <Icon>
                  <path d="M20 21a8 8 0 0 0-16 0" />
                  <circle cx="12" cy="7" r="4" />
                </Icon>
                <input
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="Como podemos te chamar?"
                  minLength={signup ? 2 : undefined}
                  maxLength={100}
                  required={signup}
                />
              </span>
            </label>
            <label>
              E-mail
              <span className="field">
                <Icon>
                  <rect x="3" y="5" width="18" height="14" rx="2" />
                  <path d="m3 7 9 6 9-6" />
                </Icon>
                <input
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="voce@email.com"
                  autoComplete="email"
                  required
                />
              </span>
            </label>
            <label>
              Senha
              <span className="field">
                <Icon>
                  <rect x="4" y="10" width="16" height="11" rx="2" />
                  <path d="M8 10V7a4 4 0 0 1 8 0v3" />
                </Icon>
                <input
                  type="password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="Mínimo de 8 caracteres"
                  minLength={8}
                  maxLength={128}
                  autoComplete={signup ? "new-password" : "current-password"}
                  required
                />
              </span>
            </label>
            {signup && (
              <label>
                Confirmar senha
                <span className="field">
                  <Icon>
                    <rect x="4" y="10" width="16" height="11" rx="2" />
                    <path d="M8 10V7a4 4 0 0 1 8 0v3" />
                  </Icon>
                  <input
                    type="password"
                    value={confirm}
                    onChange={(e) => setConfirm(e.target.value)}
                    placeholder="Digite a senha novamente"
                    required
                  />
                </span>
              </label>
            )}
            {error && <p className="form-error">{error}</p>}
            <button className="primary-button" type="submit" disabled={loading}>
              {loading ? "Aguarde..." : signup ? "Criar minha conta" : "Entrar na plataforma"}{" "}
              <span>→</span>
            </button>
          </form>
          
        </div>
      </section>
    </main>
  )
}

function Dashboard({ user, token, onExit }: { user: User; token: string; onExit: () => void }) {
  const [keyword, setKeyword] = useState("")
  const [channel, setChannel] = useState("")
  const [sort, setSort] = useState("Relevância")
  const [history, setHistory] = useState<Search[]>([])
  const [activeView, setActiveView] = useState<"search" | "history">("search")
  const [searched, setSearched] = useState(false)
  const [loading, setLoading] = useState(false)
  const [chatting, setChatting] = useState(false)
  const [error, setError] = useState("")
  const [videos, setVideos] = useState<ApiVideo[]>([])
  const [videoPage, setVideoPage] = useState(0)
  const [videosPerPage, setVideosPerPage] = useState(() =>
    window.innerWidth <= 760 ? 1 : window.innerWidth <= 1100 ? 2 : 4,
  )
  const [contentModal, setContentModal] = useState<{
    video: ApiVideo
    kind: "description" | "transcript"
  } | null>(null)
  const [activeSearchId, setActiveSearchId] = useState<number | null>(null)
  const [question, setQuestion] = useState("")
  const [messages, setMessages] = useState<Message[]>([])
  const videoPageCount = Math.max(1, Math.ceil(videos.length / videosPerPage))
  const visibleVideos = videos.slice(
    videoPage * videosPerPage,
    (videoPage + 1) * videosPerPage,
  )

  useEffect(() => {
    fetch("/api/search/history", {
      headers: { Authorization: `Bearer ${token}` },
    })
      .then(async (response) => {
        const payload = await response.json()
        if (!response.ok) throw new Error(payload.detail)
        return payload
      })
      .then((payload) => setHistory(payload.history || []))
      .catch(() => setHistory([]))
  }, [token])

  useEffect(() => {
    const updateVideosPerPage = () => {
      setVideosPerPage(
        window.innerWidth <= 760 ? 1 : window.innerWidth <= 1100 ? 2 : 4,
      )
    }
    window.addEventListener("resize", updateVideosPerPage)
    return () => window.removeEventListener("resize", updateVideosPerPage)
  }, [])

  useEffect(() => {
    setVideoPage((current) => Math.min(current, videoPageCount - 1))
  }, [videoPageCount])

  useEffect(() => {
    if (!contentModal) return
    const previousOverflow = document.body.style.overflow
    const closeOnEscape = (event: KeyboardEvent) => {
      if (event.key === "Escape") setContentModal(null)
    }
    document.body.style.overflow = "hidden"
    window.addEventListener("keydown", closeOnEscape)
    return () => {
      document.body.style.overflow = previousOverflow
      window.removeEventListener("keydown", closeOnEscape)
    }
  }, [contentModal])

  async function search(e?: FormEvent) {
    e?.preventDefault()
    if (!keyword.trim() && !channel.trim()) return
    setSearched(true)
    setLoading(true)
    setError("")
    setVideos([])
    setVideoPage(0)
    setContentModal(null)
    setActiveSearchId(null)
    setMessages([])

    try {
      const response = await fetch("/api/search", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({
          keyword: keyword.trim(),
          channel: channel.trim(),
          order: sort === "Visualizações" ? "viewCount" : "relevance",
        }),
      })
      const payload = await response.json()
      if (!response.ok)
        throw new Error(payload.detail || "Não foi possível concluir a busca.")
      setVideos(payload.videos)
      setActiveSearchId(payload.searchId)
      setMessages(
        payload.suggestion ? [{ from: "ai", text: payload.suggestion }] : [],
      )
      setHistory((previous) => [
        {
          id: payload.searchId,
          keyword: keyword.trim() || "Todos os temas",
          channel: channel.trim() || "Todos os canais",
          sort,
          date: "Agora",
        },
        ...previous.filter((item) => item.id !== payload.searchId),
      ].slice(0, 10))
    } catch (requestError) {
      setError(
        requestError instanceof Error ? requestError.message : "Erro inesperado.",
      )
    } finally {
      setLoading(false)
    }
  }

  async function selectHistory(item: Search) {
    setKeyword(item.keyword === "Todos os temas" ? "" : item.keyword)
    setChannel(item.channel === "Todos os canais" ? "" : item.channel)
    setSort(item.sort)
    setActiveView("search")
    setSearched(true)
    setLoading(true)
    setError("")
    setContentModal(null)
    setVideoPage(0)
    try {
      const response = await fetch(`/api/search/${item.id}`, {
        headers: { Authorization: `Bearer ${token}` },
      })
      const payload = await response.json()
      if (!response.ok)
        throw new Error(payload.detail || "Não foi possível abrir esta busca.")
      setVideos(payload.videos || [])
      setMessages(
        (payload.messages || []).map(
          (message: { role: "assistant" | "user"; content: string }) => ({
            from: message.role === "assistant" ? "ai" : "user",
            text: message.content,
          }),
        ),
      )
      setActiveSearchId(payload.id)
    } catch (requestError) {
      setVideos([])
      setMessages([])
      setActiveSearchId(null)
      setError(
        requestError instanceof Error ? requestError.message : "Erro inesperado.",
      )
    } finally {
      setLoading(false)
    }
  }

  async function sendMessage(e: FormEvent) {
    e.preventDefault()
    if (!question.trim() || chatting || !activeSearchId) return
    const q = question.trim()
    const nextMessages: Message[] = [...messages, { from: "user", text: q }]
    setMessages(nextMessages)
    setQuestion("")
    setChatting(true)
    try {
      const response = await fetch("/api/chat", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({
          message: q,
          searchId: activeSearchId,
        }),
      })
      const payload = await response.json()
      if (!response.ok)
        throw new Error(payload.detail || "Não foi possível responder.")
      setMessages((previous) => [
        ...previous,
        { from: "ai", text: payload.answer },
      ])
    } catch (requestError) {
      setMessages((previous) => [
        ...previous,
        {
          from: "ai",
          text:
            requestError instanceof Error
              ? requestError.message
              : "Erro inesperado.",
        },
      ])
    } finally {
      setChatting(false)
    }
  }

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <Logo />
        <nav>
          <span className="nav-title">PLATAFORMA</span>
          <button
            className={`nav-item ${activeView === "search" ? "active" : ""}`}
            type="button"
            onClick={() => setActiveView("search")}
          >
            <Icon>
              <circle cx="11" cy="11" r="7" />
              <path d="m20 20-4-4" />
            </Icon>
            <span>Buscador</span>
          </button>
          <button
            className={`nav-item ${activeView === "history" ? "active" : ""}`}
            type="button"
            onClick={() => setActiveView("history")}
          >
            <Icon>
              <path d="M3 12a9 9 0 1 0 3-6.7L3 8" />
              <path d="M3 3v5h5M12 7v5l3 2" />
            </Icon>
            <span>Histórico</span>
          </button>
        </nav>
        <div className="sidebar-bottom">
          <button className="profile" onClick={onExit} title="Sair">
            <span className="profile-avatar">
              {user.name.slice(0, 2).toUpperCase()}
            </span>
            <span>
              <strong>{user.name}</strong>
              <small>Plano Creator</small>
            </span>
            <span className="more">•••</span>
          </button>
        </div>
      </aside>

      <main className="workspace">
        <header className="topbar">
          <div className="mobile-logo">
            <Logo />
          </div>
          <div>
            <p className="breadcrumb">
              PLATAFORMA <span>/</span> {activeView === "search" ? "BUSCADOR" : "HISTÓRICO"}
            </p>
            <h1>
              {activeView === "search" ? (
                <>Encontre vídeos que <em>performam.</em></>
              ) : (
                <>Continue de onde você <em>parou.</em></>
              )}
            </h1>
          </div>
        </header>

        <div className="content">
          {activeView === "search" ? (
          <>
          <section className="search-card">
            <div className="section-heading">
              <div>
                <span className="section-number">01</span>
                <span className="eyebrow">DESCUBRA OPORTUNIDADES</span>
                <h2>O que você quer encontrar?</h2>
              </div>
            </div>
            <form className="search-form" onSubmit={search}>
              <label className="wide">
                Palavra-chave
                <span className="field">
                  <Icon>
                    <circle cx="11" cy="11" r="7" />
                    <path d="m20 20-4-4" />
                  </Icon>
                  <input
                    value={keyword}
                    onChange={(e) => setKeyword(e.target.value)}
                    placeholder="Ex: marketing digital"
                  />
                </span>
              </label>
              <label className="wide">
                <span>
                  Canal <small>(ID ou nome)</small>
                </span>
                <span className="field">
                  <Icon>
                    <path d="M20 21a8 8 0 0 0-16 0" />
                    <circle cx="12" cy="7" r="4" />
                  </Icon>
                  <input
                    value={channel}
                    onChange={(e) => setChannel(e.target.value)}
                    placeholder="Todos os canais"
                  />
                </span>
              </label>
              <label className="sort">
                Ordenar por
                <span className="field">
                  <select
                    value={sort}
                    onChange={(e) => setSort(e.target.value)}
                  >
                    <option>Relevância</option>
                    <option>Visualizações</option>
                  </select>
                </span>
              </label>
              <button
                className="search-submit"
                type="submit"
                disabled={loading || (!keyword.trim() && !channel.trim())}
              >
                <Icon>
                  <circle cx="11" cy="11" r="7" />
                  <path d="m20 20-4-4" />
                </Icon>{" "}
                {loading ? "Analisando..." : "Buscar vídeos"}
              </button>
            </form>
          </section>

          {searched && (
            <section className="results-section">
              <div className="results-heading">
                <div>
                  <span className="section-number">02</span>
                  <span className="eyebrow">RESULTADOS DA BUSCA</span>
                  <h2>Vídeos em destaque</h2>
                </div>
                <span className="result-count">
                  <b>{videos.length}</b> vídeos encontrados
                </span>
              </div>
              {loading && (
                <div className="status-panel loading-panel">
                  <span className="loading-spinner" />
                  <div>
                    <strong>Buscando e analisando os vídeos</strong>
                    <p>Buscando transcrições e analisando thumbnails, títulos, descrições e conteúdo.</p>
                  </div>
                </div>
              )}
              {!loading && error && <div className="status-panel error-panel">{error}</div>}
              {!loading && !error && (
                <div className="video-grid" key={videoPage}>
                {visibleVideos.map((video) => (
                  <article className="video-card" key={video.videoId}>
                    <div className="thumbnail">
                      <img src={video.thumbnail.url} alt={`Thumbnail de ${video.title}`} />
                      <span className="duration">{formatDuration(video.duration)}</span>
                      <button
                        aria-label={`Reproduzir ${video.title}`}
                        onClick={() =>
                          window.open(
                            `https://www.youtube.com/watch?v=${video.videoId}`,
                            "_blank",
                            "noopener,noreferrer",
                          )
                        }
                      >
                        <span>▶</span>
                      </button>
                    </div>
                    <div className="video-body">
                      <div className="channel-line">
                        <span className="channel-avatar">
                          {video.channelTitle.charAt(0)}
                        </span>
                        <strong>{video.channelTitle}</strong>
                        <span className="verified">✓</span>
                      </div>
                      <h3>{video.title}</h3>
                      <div className="stats">
                        <span>
                          <Icon size={15}>
                            <path d="M2 12s3.5-6 10-6 10 6 10 6-3.5 6-10 6S2 12 2 12Z" />
                            <circle cx="12" cy="12" r="2.5" />
                          </Icon>
                          {formatMetric(video.viewCount)}
                        </span>
                        <span>
                          <Icon size={15}>
                            <path d="M7 10v11H3V10h4Zm0 9h10.5a2 2 0 0 0 2-1.7l1-6A2 2 0 0 0 18.5 9H15l1-4.5A2 2 0 0 0 14 2l-4 8H7" />
                          </Icon>
                          {formatMetric(video.likeCount)}
                        </span>
                      </div>
                      <div className="subscribers">
                        <span>INSCRITOS</span>
                        <strong>{formatMetric(video.subscriberCount)}</strong>
                      </div>
                      <button
                        className="description-button"
                        type="button"
                        onClick={() => setContentModal({ video, kind: "description" })}
                      >
                        Ver descrição do vídeo
                      </button>
                      <button
                        className="description-button transcript-button"
                        type="button"
                        disabled={!video.transcript}
                        onClick={() => setContentModal({ video, kind: "transcript" })}
                      >
                        {video.transcript
                          ? "Ver transcrição"
                          : "Não foi possível encontrar a transcrição"}
                      </button>
                    </div>
                  </article>
                ))}
                </div>
              )}
              {videos.length > 0 && (
              <div className="pagination" aria-label="Navegação dos vídeos">
                <button
                  type="button"
                  aria-label="Vídeos anteriores"
                  disabled={videoPage === 0}
                  onClick={() => setVideoPage((current) => Math.max(0, current - 1))}
                >
                  ←
                </button>
                <span>
                  <b>{videoPage + 1}</b> / {videoPageCount}
                </span>
                <button
                  type="button"
                  aria-label="Próximos vídeos"
                  disabled={videoPage >= videoPageCount - 1}
                  onClick={() =>
                    setVideoPage((current) => Math.min(videoPageCount - 1, current + 1))
                  }
                >
                  →
                </button>
              </div>
              )}
            </section>
          )}

          {searched && !loading && !error && (
          <section className="ai-section">
            <div className="ai-heading">
              <div className="ai-orb">✦</div>
              <div>
                <span className="eyebrow">GROWTUBE AI</span>
                <h2>Converse com seus resultados</h2>
              </div>
              <span className="online">
                <i /> Online
              </span>
            </div>
            <div className="chat-window">
              {messages.map((message, index) => (
                <div className={`message ${message.from}`} key={index}>
                  {message.from === "ai" && (
                    <span className="bot-avatar">✦</span>
                  )}
                  <div>
                    <span>
                      {message.from === "ai" ? "GrowTube AI" : "Você"}
                    </span>
                    <MessageContent message={message} />
                  </div>
                </div>
              ))}
              {chatting && (
                <div className="message ai">
                  <span className="bot-avatar">✦</span>
                  <div>
                    <span>GrowTube AI</span>
                    <div className="message-content typing-message">
                      <p>Analisando os resultados...</p>
                    </div>
                  </div>
                </div>
              )}
            </div>
            <form className="chat-form" onSubmit={sendMessage}>
              <input
                value={question}
                onChange={(e) => setQuestion(e.target.value)}
                placeholder="Pergunte algo sobre os vídeos encontrados..."
              />
              <button
                type="submit"
                aria-label="Enviar pergunta"
                disabled={chatting || !question.trim() || !activeSearchId}
              >
                <Icon>
                  <path d="m22 2-7 20-4-9-9-4 20-7Z" />
                  <path d="M22 2 11 13" />
                </Icon>
              </button>
            </form>
            <p className="chat-hint">
              A IA pode cometer erros. Verifique informações importantes.
            </p>
          </section>
          )}
          </>
          ) : (
            <section className="history-page">
              <div className="history-page-heading">
                <div>
                  <span className="eyebrow">SUAS ANÁLISES</span>
                  <h2>Histórico de buscas</h2>
                  <p>Reabra uma análise para consultar os vídeos e continuar a conversa com a IA.</p>
                </div>
                <span className="history-count">{history.length} buscas</span>
              </div>
              {history.length ? (
                <div className="history-list">
                  {history.map((item) => (
                    <button
                      className="history-list-item"
                      type="button"
                      key={item.id}
                      onClick={() => selectHistory(item)}
                    >
                      <span className="history-list-icon">
                        <Icon>
                          <path d="M3 12a9 9 0 1 0 3-6.7L3 8" />
                          <path d="M3 3v5h5M12 7v5l3 2" />
                        </Icon>
                      </span>
                      <span className="history-list-copy">
                        <strong>{item.keyword}</strong>
                        <small>{item.channel} · {item.sort}</small>
                      </span>
                      <time>{formatSearchDate(item.date)}</time>
                      <span className="history-open-label">Abrir busca</span>
                    </button>
                  ))}
                </div>
              ) : (
                <div className="history-empty">
                  <Icon size={28}>
                    <path d="M3 12a9 9 0 1 0 3-6.7L3 8" />
                    <path d="M3 3v5h5M12 7v5l3 2" />
                  </Icon>
                  <strong>Nenhuma busca realizada</strong>
                  <p>Suas próximas análises aparecerão aqui.</p>
                  <button type="button" onClick={() => setActiveView("search")}>
                    Fazer uma busca
                  </button>
                </div>
              )}
            </section>
          )}
        </div>
      </main>
      {contentModal && (
        <div
          className="description-modal-backdrop"
          role="presentation"
          onMouseDown={(event) => {
            if (event.currentTarget === event.target) setContentModal(null)
          }}
        >
          <section
            className="description-modal"
            role="dialog"
            aria-modal="true"
            aria-labelledby="description-modal-title"
          >
            <div className="description-modal-header">
              <div>
                <span className="eyebrow">
                  {contentModal.kind === "description"
                    ? "DESCRIÇÃO DO VÍDEO"
                    : "TRANSCRIÇÃO DO VÍDEO"}
                </span>
                <h2 id="description-modal-title">{contentModal.video.title}</h2>
              </div>
              <button
                type="button"
                aria-label="Fechar conteúdo"
                onClick={() => setContentModal(null)}
              >
                ×
              </button>
            </div>
            <div className="description-modal-text">
              {contentModal.kind === "description"
                ? contentModal.video.description.trim() || "Este vídeo não possui descrição."
                : contentModal.video.transcript ||
                  "Não foi possível encontrar a transcrição deste vídeo."}
            </div>
          </section>
        </div>
      )}
    </div>
  )
}

export default function App() {
  const [user, setUser] = useState<User | null>(null)
  const [token, setToken] = useState(() => localStorage.getItem("growtube_token") || "")
  const [checkingSession, setCheckingSession] = useState(Boolean(token))

  useEffect(() => {
    if (!token) return
    fetch("/api/auth/me", { headers: { Authorization: `Bearer ${token}` } })
      .then(async (response) => {
        const payload = await response.json()
        if (!response.ok) throw new Error(payload.detail)
        setUser(payload.user)
      })
      .catch(() => {
        localStorage.removeItem("growtube_token")
        setToken("")
      })
      .finally(() => setCheckingSession(false))
  }, [token])

  function enter(authenticatedUser: User, authenticatedToken: string) {
    localStorage.setItem("growtube_token", authenticatedToken)
    setToken(authenticatedToken)
    setUser(authenticatedUser)
    setCheckingSession(false)
  }

  async function exit() {
    try {
      await fetch("/api/auth/logout", {
        method: "POST",
        headers: { Authorization: `Bearer ${token}` },
      })
    } finally {
      localStorage.removeItem("growtube_token")
      setToken("")
      setUser(null)
    }
  }

  if (checkingSession) return <main className="session-loading">Carregando...</main>
  if (!user || !token) return <AuthScreen onEnter={enter} />
  return <Dashboard user={user} token={token} onExit={exit} />
}

