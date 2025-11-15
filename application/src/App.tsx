import { useMemo, useState } from "react";
import type { FormEvent } from "react";
import { api } from "./api";
import type { Assignment, PulseResponse, Task, UserPayload } from "./types";
import {
  heroArt,
  focusOptions,
  modeOptions,
  cityOptions,
  infoHighlights,
  achievements,
  quickActions,
  sosPrograms,
  esgStories,
} from "./data";
import "./App.css";

const citySynonyms: Record<string, string> = {
  "мск": "москва",
  "москва": "москва",
  "санкт-петербург": "санкт-петербург",
  "санктпетербург": "санкт-петербург",
  "спб": "санкт-петербург",
  "питер": "санкт-петербург",
  "казань": "казань",
  "екатеринбург": "екатеринбург",
  "новосибирск": "новосибирск",
  "сочи": "сочи",
  "тула": "тула",
};

const normalizeCityValue = (value: string): string => {
  const clean = value.trim().toLowerCase();
  if (!clean) return "";
  return citySynonyms[clean] ?? clean;
};

const initialPayload: UserPayload = {
  max_user_id: "vk-777",
  display_name: "",
  city: cityOptions[0],
  availability_minutes: 60,
  preferred_modes: ["online"],
  focus_tags: ["Поддержка семей"],
  motivation: "Хочу помочь семьям рядом",
};

type Notice = { type: "success" | "error"; text: string } | null;

function App() {
  const [payload, setPayload] = useState<UserPayload>(initialPayload);
  const [step, setStep] = useState(0);
  const [userId, setUserId] = useState<number | null>(null);
  const [pulse, setPulse] = useState<PulseResponse | null>(null);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [assignments, setAssignments] = useState<Assignment[]>([]);
  const [notice, setNotice] = useState<Notice>(null);
  const [loading, setLoading] = useState(false);
  const [claiming, setClaiming] = useState<string | null>(null);
  const [filters, setFilters] = useState({
    query: "",
    mode: "all",
    focus: "all",
    cityOnly: true,
    remoteOnly: false,
    cityChoice: cityOptions[0],
    useCustomCity: false,
    customCity: "",
  });

  const profileCitySelectValue = cityOptions.includes(payload.city) ? payload.city : "other";
  const cityValue = payload.city || cityOptions[0];

  const stepValid = useMemo(() => {
    if (step === 0) return Boolean(payload.display_name && payload.max_user_id && payload.city);
    if (step === 1) return payload.focus_tags.length > 0;
    return payload.preferred_modes.length > 0 && payload.availability_minutes >= 15;
  }, [step, payload]);

  const filteredTasks = useMemo(
    () =>
      tasks.filter((task) => {
        const filterCityValue = filters.useCustomCity && filters.customCity.trim() ? filters.customCity : filters.cityChoice;
        const normalizedFilterCity = normalizeCityValue(filterCityValue);
        if (filters.mode !== "all" && task.mode !== filters.mode) return false;
        if (filters.focus !== "all" && !task.tags.includes(filters.focus)) return false;
        if (filters.cityOnly && normalizedFilterCity) {
          const normalizedTaskCity = normalizeCityValue(task.location_city ?? "");
          if (!normalizedTaskCity || normalizedTaskCity !== normalizedFilterCity) return false;
        }
        if (filters.remoteOnly && !task.is_remote) return false;
        if (filters.query) {
          return `${task.title} ${task.summary}`.toLowerCase().includes(filters.query.toLowerCase());
        }
        return true;
      }),
    [tasks, filters],
  );

  const commitment = pulse?.summary.minutes_commitment ?? payload.availability_minutes;

  const pulsePlan = useMemo(() => {
    if (!pulse) return [];
    const plan: string[] = [];
    const upcoming =
      achievements.find((achievement) => commitment < achievement.minutes) ?? achievements[achievements.length - 1];
    if (pulse.summary.actions_due_this_week > 0) {
      plan.push(
        `Закрой ${pulse.summary.actions_due_this_week} задач${pulse.summary.actions_due_this_week === 1 ? "" : "и"} на этой неделе, чтобы держать пульс.`,
      );
    } else {
      plan.push("Сейчас нет срочных задач — открой каталог и выбери вдохновляющие кейсы.");
    }
    if (upcoming && upcoming.minutes > commitment) {
      const minutesToNext = upcoming.minutes - commitment;
      plan.push(`До значка «${upcoming.title}» осталось ${minutesToNext} минут — добавь задачи, которые точно засчитывают время.`);
    } else {
      plan.push("Ты уже близок к вершине — предложи новую тему инициативы или попроси встречу.");
    }
    if (pulse.summary.potential_points > 0) {
      plan.push(`Баллов MAX у тебя ${pulse.summary.potential_points} — обменяй их на мастер-классы и встречи.`);
    } else {
      plan.push("Баллов пока нет — подари свои минуты и следи за обновлениями в пульсе.");
    }
    return plan;
  }, [pulse, commitment, achievements]);

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!stepValid) {
      setNotice({ type: "error", text: "Заполни обязательные поля." });
      return;
    }
    if (step < 2) {
      setStep((prev) => prev + 1);
      return;
    }
    setLoading(true);
    setNotice(null);
    try {
      const user = await api.createUser(payload);
      setUserId(user.id);
      const [pulseResponse, , allTasks, userAssignments] = await Promise.all([
        api.fetchPulse(user.id),
        api.fetchImpactFeed(),
        api.fetchTasks(),
        api.fetchAssignments(user.id),
      ]);
      setPulse(pulseResponse);
      setTasks(allTasks);
      setAssignments(userAssignments);
      setNotice({ type: "success", text: "Профиль обновлён." });
    } catch (error) {
      setNotice({ type: "error", text: error instanceof Error ? error.message : "Ошибка при синхронизации." });
    } finally {
      setLoading(false);
    }
  };

  const refreshPulse = async () => {
    if (!userId) return;
    setLoading(true);
    try {
      const pulseResponse = await api.fetchPulse(userId);
      setPulse(pulseResponse);
      setNotice({ type: "success", text: "Пульс обновлён." });
    } catch (error) {
      setNotice({ type: "error", text: error instanceof Error ? error.message : "Не удалось обновить." });
    } finally {
      setLoading(false);
    }
  };

  const handleAssignment = async (task: Task) => {
    if (!userId) {
      setNotice({ type: "error", text: "Сначала зарегистрируйся." });
      return;
    }
    setClaiming(task.id);
    try {
      const assignment = await api.createAssignment({ user_id: userId, task_id: task.id });
      setAssignments((prev) => [...prev, assignment]);
      setNotice({ type: "success", text: `Задача "${task.title}" взята.` });
    } catch (error) {
      setNotice({ type: "error", text: error instanceof Error ? error.message : "Не удалось взять задачу." });
    } finally {
      setClaiming(null);
    }
  };

  const handleStatusChange = async (assignmentId: number, status: string) => {
    try {
      await api.updateAssignment(assignmentId, { status });
      setAssignments((prev) =>
        prev.map((assignment) => (assignment.id === assignmentId ? { ...assignment, status } : assignment)),
      );
      setNotice({ type: "success", text: "Статус обновлён." });
      await refreshPulse();
    } catch (error) {
      setNotice({ type: "error", text: error instanceof Error ? error.message : "Не удалось обновить." });
    }
  };

  const handleCancel = async (assignmentId: number) => {
    try {
      await api.updateAssignment(assignmentId, { status: "cancelled" });
      setAssignments((prev) => prev.filter((assignment) => assignment.id !== assignmentId));
      setNotice({ type: "success", text: "Задача отменена." });
      await refreshPulse();
    } catch (error) {
      setNotice({ type: "error", text: error instanceof Error ? error.message : "Не удалось отменить." });
    }
  };

  return (
    <div className="app">
      <header className="hero">
        <div className="hero__content">
          <div>
            <p className="eyebrow">MAX Compassion Loop</p>
            <h1>Твой ESG-ритм с понятными задачами</h1>
            <p className="subtitle">Приложение связывает тебя с фондами MAX и VK.</p>
            <div className="hero__badges">
              <span>#community</span>
              <span>#esg</span>
              <span>#max</span>
            </div>
          </div>
          <div className="hero__metrics">
            <article>
              <small>Готовность, мин</small>
              <strong>{commitment}</strong>
              <p>Сколько минут остаётся на новые задачи.</p>
            </article>
            <article>
              <small>Темы</small>
              <strong>{payload.focus_tags.join(", ")}</strong>
              <p>Это влияет на выдачу задач.</p>
            </article>
            <article>
              <small>Город</small>
              <strong>{cityValue || "—"}</strong>
              <p>Система подбирает рядом с тобой.</p>
            </article>
          </div>
        </div>
        <div className="hero__art-panel">
          <div className="hero__art" style={{ backgroundImage: `url(${heroArt})` }}>
            <div className="hero__art-badge">
              <span>VK ESG</span>
              <p>Статус: онлайн</p>
              <strong>+50 новых минут в нотификации</strong>
            </div>
          </div>
        </div>
      </header>

      <section className="card clarity">
        <div className="clarity__grid">
          {infoHighlights.map((item) => (
            <article key={item.title}>
              <h3>{item.title}</h3>
              <p>{item.description}</p>
            </article>
          ))}
        </div>
      </section>

      {notice && (
        <div className={`toast ${notice.type}`}>
          <span>{notice.text}</span>
          <button onClick={() => setNotice(null)}>×</button>
        </div>
      )}

      <section className="card onboarding">
        <div className="card-heading">
          <h2>Паспорт волонтёра</h2>
          <span>Шаг {step + 1}/3</span>
        </div>
        <ol className="stepper">
          {["Профиль", "Фокус", "Ресурс"].map((label, index) => (
            <li key={label} className={index === step ? "active" : index < step ? "done" : ""}>
              <span>{index + 1}</span>
              <div>
                <strong>{label}</strong>
                <p>
                  {index === 0 && "Имя, ID, город"}
                  {index === 1 && "Темы и форматы"}
                  {index === 2 && "Минуты на неделю"}
                </p>
              </div>
            </li>
          ))}
        </ol>

        <form onSubmit={handleSubmit} className="wizard-form">
          {step === 0 && (
            <div className="grid two">
              <label>
                <span>Имя</span>
                <input
                  value={payload.display_name}
                  onChange={(event) => setPayload({ ...payload, display_name: event.target.value })}
                  required
                />
              </label>
              <label>
                <span>MAX user ID</span>
                <input
                  value={payload.max_user_id}
                  onChange={(event) => setPayload({ ...payload, max_user_id: event.target.value })}
                  required
                />
              </label>
              <label>
                <span>Город</span>
                <div className="city-field">
                  <select
                    value={profileCitySelectValue}
                    onChange={(event) => {
                      const { value } = event.target;
                      if (value !== "other") {
                        setPayload((prev) => ({ ...prev, city: value }));
                      }
                    }}
                  >
                    {cityOptions.map((city) => (
                      <option key={city} value={city}>
                        {city}
                      </option>
                    ))}
                    <option value="other">Другое</option>
                  </select>
                  {profileCitySelectValue === "other" && (
                    <input
                      placeholder="Введите город"
                      value={payload.city}
                      onChange={(event) => setPayload((prev) => ({ ...prev, city: event.target.value }))}
                    />
                  )}
                </div>
              </label>
              <label className="full">
                <span>Мотивация</span>
                <textarea
                  value={payload.motivation}
                  onChange={(event) => setPayload({ ...payload, motivation: event.target.value })}
                />
              </label>
            </div>
          )}
          {step === 1 && (
            <fieldset>
              <legend>Темы</legend>
              <div className="chip-grid">
                {focusOptions.map((tag) => (
                  <button
                    key={tag}
                    type="button"
                    className={payload.focus_tags.includes(tag) ? "chip active" : "chip"}
                    onClick={() =>
                      setPayload((prev) => {
                        const exists = prev.focus_tags.includes(tag);
                        return {
                          ...prev,
                          focus_tags: exists ? prev.focus_tags.filter((item) => item !== tag) : [...prev.focus_tags, tag],
                        };
                      })
                    }
                  >
                    {tag}
                  </button>
                ))}
              </div>
            </fieldset>
          )}
          {step === 2 && (
            <div className="grid two">
              <label>
                <span>Минут на неделю</span>
                <input
                  type="number"
                  min={15}
                  max={240}
                  value={payload.availability_minutes}
                  onChange={(event) => setPayload({ ...payload, availability_minutes: Number(event.target.value) })}
                />
              </label>
              <label>
                <span>Формат</span>
                <div className="chip-grid">
                  {modeOptions.map((mode) => (
                    <button
                      key={mode.value}
                      type="button"
                      className={payload.preferred_modes.includes(mode.value) ? "chip active" : "chip"}
                      onClick={() =>
                        setPayload((prev) => ({
                          ...prev,
                          preferred_modes: prev.preferred_modes.includes(mode.value)
                            ? prev.preferred_modes.filter((item) => item !== mode.value)
                            : [...prev.preferred_modes, mode.value],
                        }))
                      }
                    >
                      {mode.label}
                    </button>
                  ))}
                </div>
              </label>
            </div>
          )}
          <div className="form-actions">
            {step > 0 && (
              <button type="button" className="btn ghost" onClick={() => setStep((prev) => prev - 1)}>
                Назад
              </button>
            )}
            <button type="submit" className="btn primary" disabled={loading}>
              {step < 2 ? "Далее" : loading ? "Синхронизация..." : "Собрать подбор"}
            </button>
          </div>
        </form>
      </section>

      {userId && pulse && (
        <>
          <section className="card insights">
            <div className="card-heading">
              <div>
                <h2>ESG-пульс</h2>
                <p>Показывает, где ты уже помог и куда идти дальше.</p>
              </div>
              <button className="btn ghost" onClick={refreshPulse}>
                Обновить
              </button>
            </div>
            <div className="summary-grid">
              <article>
                <small>Действий</small>
                <strong className="summary-value">{pulse.summary.actions_due_this_week}</strong>
                <p>Сколько дел надо закрыть.</p>
              </article>
              <article>
                <small>Минут вовлечения</small>
                <strong className="summary-value">{pulse.summary.minutes_commitment}</strong>
                <p>Сколько времени уже вложено.</p>
              </article>
              <article>
                <small>Баллы MAX</small>
                <strong className="summary-value">{pulse.summary.potential_points}</strong>
                <p>Можно обменять на встречи и события.</p>
              </article>
            </div>
            <div className="pulse-plan">
              <h3>Что делать дальше</h3>
              <ul>
                {pulsePlan.map((item, index) => (
                  <li key={`${index}-${item}`}>{item}</li>
                ))}
              </ul>
            </div>
            <div className="quick-actions">
              {quickActions.map((action) => (
                <span key={action}>{action}</span>
              ))}
            </div>
          </section>

          <section className="card recommended">
            <div className="card-heading">
              <div>
                <h2>Задачи</h2>
                <p>Мы подбираем по твоим фильтрам.</p>
              </div>
            </div>
            <div className="recommended-grid">
              {pulse.recommended.map((item) => (
                <article key={item.task.id}>
                  <header>
                    <div>
                      <p className="task-mode">{item.task.mode}</p>
                      <h3>{item.task.title}</h3>
                    </div>
                    <span className="score">{item.affinity_score}</span>
                  </header>
                  <p className="reason">{item.reason}</p>
                  <ul className="meta">
                    <li>{item.task.location_city}</li>
                    <li>{item.task.duration_minutes} мин</li>
                  </ul>
                  <button className="btn secondary" disabled={claiming === item.task.id} onClick={() => handleAssignment(item.task)}>
                    {claiming === item.task.id ? "Добавляем..." : "Взять в работу"}
                  </button>
                </article>
              ))}
            </div>
          </section>

          <section className="card achievements">
            <h2>Достижения</h2>
            <div className="achievements-grid">
              {achievements.map((achievement) => (
                <article key={achievement.title}>
                  <header>
                    <h3>{achievement.title}</h3>
                    <span>{achievement.detail}</span>
                  </header>
                  <p>{achievement.reward}</p>
                  <div className="progress-bar">
                    <div style={{ width: `${Math.min(100, ((pulse.summary.minutes_commitment ?? 0) / achievement.minutes) * 100)}%` }} />
                  </div>
                  <small>До награды {achievement.minutes} минут</small>
                </article>
              ))}
            </div>
          </section>

          <section className="grid-responsive">
            <div className="card explorer">
              <div className="card-heading">
                <div>
                  <h2>Каталог задач</h2>
                  <p>Фильтры подставляют подходящие кейсы.</p>
                </div>
              </div>
            <div className="filters">
              <input
                type="search"
                placeholder="Поиск"
                value={filters.query}
                onChange={(event) => setFilters((prev) => ({ ...prev, query: event.target.value }))}
              />
              <select value={filters.mode} onChange={(event) => setFilters((prev) => ({ ...prev, mode: event.target.value }))}>
                <option value="all">Все форматы</option>
                {modeOptions.map((mode) => (
                  <option key={mode.value} value={mode.value}>
                    {mode.label}
                  </option>
                ))}
              </select>
              <select value={filters.focus} onChange={(event) => setFilters((prev) => ({ ...prev, focus: event.target.value }))}>
                <option value="all">Все темы</option>
                {focusOptions.map((tag) => (
                  <option key={tag} value={tag}>
                    {tag}
                  </option>
                ))}
              </select>
              <div className="city-filter">
                <select
                  value={filters.cityChoice}
                  onChange={(event) => setFilters((prev) => ({ ...prev, cityChoice: event.target.value }))}
                >
                  {cityOptions.map((city) => (
                    <option key={city} value={city}>
                      {city}
                    </option>
                  ))}
                  <option value="other">Ввести свой город</option>
                </select>
                <label className="toggle inline">
                  <input
                    type="checkbox"
                    checked={filters.useCustomCity}
                    onChange={(event) =>
                      setFilters((prev) => ({
                        ...prev,
                        useCustomCity: event.target.checked,
                        customCity: event.target.checked ? prev.customCity : "",
                      }))
                    }
                  />
                  Своё место
                </label>
                {filters.useCustomCity && (
                  <input
                    placeholder="Например, СПб"
                    value={filters.customCity}
                    onChange={(event) => setFilters((prev) => ({ ...prev, customCity: event.target.value }))}
                  />
                )}
              </div>
              <label className="toggle">
                <input
                  type="checkbox"
                  checked={filters.cityOnly}
                  onChange={(event) => setFilters((prev) => ({ ...prev, cityOnly: event.target.checked }))}
                />
                Только мой город
              </label>
              <label className="toggle">
                <input
                  type="checkbox"
                  checked={filters.remoteOnly}
                  onChange={(event) => setFilters((prev) => ({ ...prev, remoteOnly: event.target.checked }))}
                />
                Только онлайн
              </label>
            </div>
              <div className="tasks-grid">
                {filteredTasks.map((task) => (
                <article key={task.id} className="task-card">
                  <header>
                    <div>
                      <p className="task-mode">{task.mode}</p>
                      <h3>{task.title}</h3>
                    </div>
                    <span className="duration">{task.duration_minutes} мин</span>
                  </header>
                  <p>{task.summary}</p>
                  {task.story_snippet && <p className="task-snippet">{task.story_snippet}</p>}
                  {task.tags.length > 0 && (
                    <div className="task-tags">
                      {task.tags.map((tag) => (
                        <span key={tag}>{tag}</span>
                      ))}
                    </div>
                  )}
                  <p className="task-fund">
                    <a href={task.fund_url} target="_blank" rel="noreferrer">
                      {task.fund_name}
                    </a>
                    <span>{task.location_city}</span>
                  </p>
                  <div className="capacity">
                    <div
                      className="capacity-progress"
                      style={{ width: `${(task.capacity_progress / task.capacity_total) * 100}%` }}
                    />
                  </div>
                  <button className="btn secondary" onClick={() => handleAssignment(task)}>
                    Взять в работу
                  </button>
                </article>
                ))}
                {filteredTasks.length === 0 && <p className="placeholder">Нет задач под фильтр.</p>}
              </div>
            </div>
            <div className="card assignments">
              <h2>Мои задачи</h2>
              <ul>
                {assignments.map((assignment) => (
                  <li key={assignment.id}>
                    <div>
                      <strong>{assignment.task_id}</strong>
                      <p>Статус: {assignment.status}</p>
                    </div>
                    <div className="assignment-actions">
                      <select value={assignment.status} onChange={(event) => handleStatusChange(assignment.id, event.target.value)}>
                        <option value="claimed">Взята</option>
                        <option value="in_progress">В процессе</option>
                        <option value="completed">Завершена</option>
                      </select>
                      <button className="btn ghost small" onClick={() => handleCancel(assignment.id)}>
                        Отменить
                      </button>
                    </div>
                  </li>
                ))}
              </ul>
            </div>
          </section>

          <section className="card stories">
            <div className="card-heading">
              <div>
                <h2>Истории фонда</h2>
                <p>Ссылки ведут на официальные страницы VK ESG.</p>
              </div>
            </div>
            <div className="stories-grid">
              {esgStories.map((story) => (
                <article key={story.title}>
                  <div className="story-media" style={{ backgroundImage: `url(${story.media})` }} />
                  <h3>{story.title}</h3>
                  <p>{story.excerpt}</p>
                  <a href={story.link} target="_blank" rel="noreferrer">
                    Подробнее →
                  </a>
                </article>
              ))}
            </div>
          </section>

          <section className="card sos">
            <div className="card-heading">
              <div>
                <h2>SOS-партнёры</h2>
                <p>Щёлкай — открываются страницы dobro.mail.ru.</p>
              </div>
            </div>
            <div className="esg-grid">
              {sosPrograms.map((program) => (
                <article key={program.title}>
                  <h3>{program.title}</h3>
                  <span className="sos-badge">{program.badge?.toUpperCase()}</span>
                  <p>{program.text}</p>
                  <a href={program.link} target="_blank" rel="noreferrer">
                    Перейти
                  </a>
                </article>
              ))}
            </div>
          </section>
        </>
      )}
    </div>
  );
}

export default App;
