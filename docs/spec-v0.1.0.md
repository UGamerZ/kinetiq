# Приложение A. Полная продуктовая спецификация v0.1.0

Следующий раздел содержит исходное ТЗ. При расхождении между ним и execution brief выше используй: явные новые указания владельца > подтверждённые возможности закреплённого Blood и обязательные требования безопасности > execution brief (режим исполнения и gates) > продуктовая спецификация (функциональные требования и семантика). Не уменьшай P0 scope без фиксации блокера и явного согласия, кроме предусмотренного переноса P1. Оценки сроков — ориентиры, не повод прекращать работу.

# Техническое задание: Blood Event Processing Framework

**Версия продукта:** v0.1.0  
**Версия ТЗ:** 1.0 · 1 января 2027 г.  
**Статус:** проект к реализации; архитектура проверена по документации, компиляция прототипов ещё не проводилась.  
**Рабочее название пакета:** `kinetiq` (не утверждённый бренд, проверить доступность перед публикацией).  
**Лицензия:** предлагается MIT; окончательное решение за владельцем проекта.

## 1. Назначение и границы

Разработать самостоятельный open-source фреймворк конкурентной обработки типизированных событий на Blood. Он должен использоваться как зависимость в приложении и обеспечивать маршрутизацию, ограниченное по ресурсам исполнение, обработку ошибок, наблюдаемость и управляемое завершение работы. Приложение определяет события, обработчики и их связи; фреймворк организует исполнение.

Целевые сценарии: обработка телеметрии, фоновые обработчики, поток входящих сетевых сообщений, blockchain indexing, асинхронные бизнес-процессы и интеграция сервисов через брокер. HTTP не является основой продукта.

**Цель первого релиза:** внешнему разработчику достаточно нескольких явных типизированных привязок, чтобы получить конкурентный pipeline с двумя независимыми подписками, политикой перегрузки, retry, диагностикой и корректным завершением. Пример должен запускаться без внешних сервисов. Второй пример демонстрирует распределённый транспорт, только если тот прошёл отдельные критерии приёмки.

### 1.1. Приоритеты

| Приоритет | Функции |
|---|---|
| P0 — блокирует релиз | Типизированный контракт, статическая топология, локальный транспорт, fan-out, конкуренция, bounded queues, явный backpressure, retry, обработчик окончательных ошибок, lifecycle, базовая middleware/наблюдаемость, тестовые utilities, документация, бенчмарки и CI |
| P1 — цель v0.1.0, отдельный gate | RabbitMQ adapter с подтверждениями публикации/обработки, reconnect и интеграционными тестами |
| P2 — не входит | Kafka/NATS, durable local log, replay/offsets, persistent workflows, event sourcing, CQRS, actors, distributed scheduling, оконные агрегаты, joins, полноценный dataflow DSL, service discovery, транзакционный outbox, автоматическая дедупликация |

Если P1 не проходит gate, допустим публичный v0.1.0 **Core Preview** без брокерного пакета; это явно указывается в README и release notes. Нельзя выдавать заглушку за работающий транспорт. Для полноценной распределённой демонстрации нужен прошедший gate адаптер. Не разрабатывать собственный брокер или runtime ради соблюдения срока.

### 1.2. Нефункциональные принципы

- Blood-first: штатная система типов, ownership и typed effects вместо имитации JVM/JS-паттернов.
- Explicit over magic: статические привязки и конфигурация вместо рефлексии, runtime scanning и скрытого service locator.
- Core не зависит от сетевого стека, брокера, HTTP, базы данных и глобального mutable singleton.
- Не использовать `unsafe` или FFI в собственном Core. FFI стороннего брокерного адаптера допускается только как отдельно документированная зависимость после аудита лицензии и capabilities; не обязательна для локального релиза.
- Предсказуемые ограничения памяти/числа обработчиков важнее неподтверждённых заявлений о zero-copy.
- Не обещать production-ready, zero-loss или exactly-once end-to-end на pre-alpha Blood.

## 2. Реальные возможности Blood и ограничения реализации

Базовая версия компилятора для предварительного планирования: **Blood 0.0.28**, отмеченная latest при проверке 01.01.2027 [S1]. Это версия языка, не версия продукта. Перед стартом закрепить её командой `blood toolchain use 0.0.28`, повторно проверить release/support status, advisories и выполнить spike-тесты. Если известная уязвимость затрагивает проект, выбрать исправленный релиз, снова прогнать spike и обновить ТЗ/ADR. Пинить зависимости через `package.lock`; не следовать dev branch в релизе.

Документы по dev-ветке служат ориентиром, а не гарантией точного совпадения с 0.0.28. Проверенные самим компилятором примеры pinned release являются источником истины. На момент составления ТЗ Blood CLI в локальной среде не обнаружен; исходный код проекта не создавался и прототипы не компилировались.

| Возможность | Подтверждено документацией | Решение проекта / проверка |
|---|---|---|
| Система эффектов | `needs`, `fails`, `service`, `layer`, `provide` [S2] | Передавать capability через service layers, не через динамический контейнер зависимостей. |
| Хранимые function values | Не переносят произвольные эффекты и failures; callback signatures ограничены; trait-методы pure [S2] | Не хранить произвольные effectful handlers в общем runtime-реестре. Статические runner/service bindings. |
| Параллельность | `std.tasks.Tasks`, `PoolTasks`, scoped forks, `with_timeout`, cancellation [S3] | Использовать штатное исполнение, без своего планировщика OS threads. |
| Каналы | `std.sync.Channel<T>`: linear MPMC, `Portable`, capacity=0 означает unbounded, try_send/try_recv, close [S3] | Только positive capacity. Явное потребление linear handles и сохранение владения на Full/Closed. |
| Shareability | В параллельных задачах доступны shareable services/state; отдельные операции блокируют OS threads [S2,S3] | Конкурентный handler должен иметь подходящие провайдеры; неподходящее состояние — compile error или отдельная сериализованная ветвь. |
| Ограничения scheduler | В dev guide для некоторых bounded loops указано максимум 64 workers и 8 MiB stack у PoolTasks worker [S3] | Проверить в pinned release, не считать один воркер «дешёвым coroutine». Малые defaults, измерять RSS и фактическую ширину. |
| Cancellation | Отмена кооперативна; не каждое blocking I/O прерывается, scope ждёт дочерних задач [S3] | Никаких обещаний hard timeout. Отдельно тестировать отмену, не создавать скрытых detached tasks. |
| Детерминированность | Виртуальное время доступно в VM-тестах, native deterministic fork может исполняться inline [S3] | Два класса тестов: VM/model и реальная native concurrency. |
| Wasm | Нативный многопоточный сценарий не эквивалентен последовательному исполнению wasm [S3] | v0.1 — native macOS/Linux; Wasm вне scope. |
| Пакеты | `package.blood`, `workspace.blood`, Git dependencies, lockfile, capability grants [S4] | Отдельные packages; минимум capabilities; проверить установку из чистого внешнего проекта. |
| Сериализация | `std.Json` derive и generics имеются [S5] | JSON codec для remote; локальный маршрут не обязан сериализовать; schema validation на границе. |
| Retry/telemetry | First-party `schedule`, `metrics`, `otel`, `config` [S6] | Переиспользовать подходящие пакеты после spike, не копировать реализации. |
| Безопасность | Early pre-alpha; ownership checker имеет известные пробелы; crypto/TLS ограничения [S1,S5] | Experimental preview, private broker demo, никакой самостоятельной криптографии, не заявлять memory safety как доказанный факт. |

### 2.1. Обязательные технические spike (до реализации Core API)

| ID | Прототип | Условие прохождения |
|---|---|---|
| SP-01 | Два разных event-типа, два статических обработчика с разными needs/fails | Компилятор проверяет wiring; нет type erasure через raw pointer; обработчик вызывается из worker scope. |
| SP-02 | Typed Channel<Envelope<T>> с move, full, close, retry | Нет потери владения, double release; unsupported payload получает понятный compile error. |
| SP-03 | Fan-out одного payload в две подписки | Явное копирование или передача безопасного shared handle проверены; зафиксирована цена копирования. |
| SP-04 | Две подписки с разными concurrency, остановка при заполненных очередях | Нет дедлока в native test, документированы реальные ограничения scheduler. |
| SP-05 | Ошибка обработчика, retry с fake clock, cooperative cancellation | VM и native tests дают ожидаемые результаты с учётом отличий runtime. |
| SP-06 | Импорт пакета из стороннего проекта с минимальными caps | Lockfile и pin воспроизводимы; Core без .Net/.Fs; grant список проверен. |
| SP-07 | Брокерный клиент: confirm, mandatory routing, manual ACK/NACK, prefetch, reconnect, TLS plan | Проверены именно тестами на RabbitMQ, не только чтением README. Если нет — P1 блокируется. |

Записать результаты в `docs/spikes.md` с версиями, минимальными исходниками, командами и диагностикой. Если SP-01 не проходит, использовать типизированный runner на подписку и явную композицию в приложении. Если SP-03 не проходит, в первой версии fan-out для cloneable типов либо явное создание отдельного payload для каждой подписки; линейные payload не копировать. Если SP-04 не проходит с long-running forks, проверить bounded try-приём и короткие work batches; при необходимости ограничить режимы, а не обходить ownership.

## 3. Архитектура

```mermaid
flowchart TD
    A[Application composition root] --> P[Typed Publisher]
    A --> B[Static subscription bindings]
    P --> R[Router / explicit fan-out]
    B --> R
    R --> Q1[Bounded queue: subscription A]
    R --> Q2[Bounded queue: subscription B]
    Q1 --> W1[Scoped worker group A]
    Q2 --> W2[Scoped worker group B]
    W1 --> H1[Typed handler A]
    W2 --> H2[Typed handler B]
    H1 --> X[Result / retry policy]
    H2 --> X
    X --> F[Failure sink / observers]
    T[Optional remote adapter] --> B
    T --> R
```

### 3.1. Компоненты и разделение ответственности

| Компонент | Обязанности |
|---|---|
| contracts | Envelope, EventKey, SubscriptionId, DispatchReceipt, Failure, policies; pure types |
| routing | Явная привязка event key к подпискам, валидация конфигурации до старта, fan-out; routing identity не равен имени типа в памяти |
| local | Ограниченная очередь для каждой подписки, admission, close/drain; никаких сетевых зависимостей |
| execution | Worker group, scoped execution, per-subscription concurrency, retry, cooperative cancellation |
| lifecycle | Start, close intake, drain, join, отчёт об остановке; никаких скрытых detached tasks |
| observability | События жизненного цикла доставки, counters, optional structured log adapter |
| transport seam | Контракт публикации и получения, возможности адаптера, классификация ошибок; без обязанности иметь общую реализацию всех семантик |
| rabbitmq | Remote codec, настройка топологии, broker confirmations, consumer ACK/NACK, reconnect |
| testing | Recording sink, fake failure/clock, fixtures, contract test suite |

### 3.2. Статическая композиция вместо динамического DI

Предпочтительный вариант: generic typed runner для каждой подписки вызывается из composition root. Приложение определяет event-типы и эффекты handler service, предоставляет layers в корне и явно связывает отправителя с подписками. Если необходим heterogeneous dispatch, приложение объявляет закрытый enum маршрутов с явным `match`; не использовать `Any`, unchecked casting, reflection, стирание эффектов или generic effect rows, пока их поддержку не доказал компилятор.

В рамках первой версии возможна небольшая ручная binding-функция. Генерация binding-адаптеров/derive — только если SP-01 подтвердит поддерживаемый способ, не блокирует Core. Не обещать API вида `app.subscribe(any_effectful_function)` с произвольной динамической регистрацией.

Dependency direction: contracts <- local/execution <- composition; rabbitmq зависит от contracts/transport seam, не наоборот. Pure policy calculation не обращается к часам и сети; effectful исполнение через layers. Stateful обработчик из нескольких воркеров использует подтверждённое shareable state или concurrency=1. Не держать Mutex во время I/O или вызова пользовательского кода.

### 3.3. Модель событий и маршрутов

- EventKey: явно заданная строка в формате `domain.event` + целочисленная schema_version >= 1; ключ стабилен между сборками.
- EventId: непрозрачный идентификатор (например, 128-bit random или переданный приложением идентификатор); генератор — injectable effect. Не считать его гарантией уникальности; тестовый источник детерминирован.
- SubscriptionId: стабильное уникальное имя в приложении, а для брокера — имя логической очереди/группы.
- Envelope<T>: event_id, event_key, schema_version, timestamp (UTC, явно epoch ms), optional correlation_id, optional causation_id, payload. Попытка обработки — Delivery metadata, не новая identity события.
- Delivery<T>: envelope, subscription_id, attempt_index, transport evidence при наличии. Каждый retry сохраняет event_id; попытки начинаются с 1.
- Payload: переносимый через каналы тип, удовлетворяющий ограничениям компилятора; multi-subscriber требует доказанной возможности копировать/клонировать payload или явной альтернативы. Запрещены невладеющие ссылки, которые живут дольше исходного scope.
- Unknown type/version: отклонить remote payload до handler, передать в failure sink/DLQ с причиной; не пытаться угадывать schema.
- Registration только до start; дубликат SubscriptionId, неоднозначная schema binding, отрицательные/нулевые лимиты — ошибки конфигурации. После start топология immutable. Hot registration вне scope.

## 4. Функциональные требования Core (P0)

| ID | Требование | Проверяемый результат |
|---|---|---|
| FR-01 | Typed events + subscriptions | Несовместимый T невозможно направить в typed handler; пример с двумя event types компилируется. |
| FR-02 | Fan-out | 1 event, 2 независимые подписки получают по 1 delivery, если обе приняли публикацию. |
| FR-03 | Competing consumers | Несколько workers одной подписки делят очередь; один принятый delivery не клонируется на всех workers. |
| FR-04 | Admission receipt | Publish сообщает Accepted/Partial/Rejected со статусом каждой целевой подписки, включая Full/Closed/NoRoute. |
| FR-05 | Bounded queue | В каждой подписке максимум capacity ожидающих доставок, отдельно максимум concurrency in-flight. Full возвращает управление, payload не теряется молча. |
| FR-06 | Retry | Успех завершает delivery; retryable error повторяется не более max_attempts с bounded delay; permanent error сразу финален. |
| FR-07 | Failure sink | После окончательной ошибки сохраняется reason, event_id, subscription_id, attempts. Если sink отказал, возвращается/регистрируется отдельная terminal failure, не считается успешным. |
| FR-08 | Lifecycle | Stop закрывает приём новых событий, дренирует принятые, отменяет по политике и возвращает ShutdownReport. |
| FR-09 | Observability | Счётчики принятых, отклонённых, завершённых, повторных, окончательно упавших, отменённых; queue depth/in-flight; handler latency. |
| FR-10 | Middleware | Типизированные pre/post hooks или service layer wrappers; минимум start/finish/failure hooks. Ошибки наблюдателя не маскируют результат handler. |
| FR-11 | Test utilities | Fake clock/ID, recording sink, проверка результатов и количества вызовов без брокера. |
| FR-12 | Transport seam | Новый адаптер не требует изменения бизнес-handler и pure contracts; различия гарантий отражены явно. |

### 4.1. Семантика локальной публикации

`publish` в v0.1 не блокируется при переполнении: использует bounded `try_send`, возвращает статус для каждой подписки. Это intentional fail-fast backpressure. Никакого автоматического drop oldest, бесконечной очереди или скрытого retry отправителя. Пользователь решает, замедлить источник, повторить только отклонённые доставки или вернуть upstream ошибку.

Fan-out не атомарен между подписками. При частичной доставке повтор всего события может создать дубликаты; в receipt возвращаются идентификаторы принявших и отклонённых подписок. Для отказавших должен быть документирован способ повторной адресной отправки того же EventId, либо приложение возвращает ошибку и применяет свою идемпотентность. `NoRoute` не считается успешной обработкой. Порядок обхода подписок стабилен по declaration order. Fan-out копирует/подготавливает отдельный payload до передачи, не хранит заимствование у publisher после возврата.

Worker может публиковать другие события с тем же nonblocking API; блокирующий publish из handler запрещён, чтобы циклическая топология не зависла при заполнении. Циклы допускаются только с явно управляемой остановкой; рекурсивный синхронный dispatch не используется. Адресная публикация и обычный fan-out различаются в API.

### 4.2. Delivery state machine

```mermaid
stateDiagram-v2
    [*] --> Offered
    Offered --> Rejected: full / closed / no route
    Offered --> Queued: accepted
    Queued --> Running: worker owns delivery
    Running --> Succeeded: success
    Running --> RetryWait: retryable and attempts remain
    RetryWait --> Running: delay elapsed
    Running --> FinalFailure: permanent / exhausted
    Running --> Cancelled: cooperative stop
    RetryWait --> Cancelled: stop
    Queued --> Cancelled: forced drain failure
    Rejected --> [*]
    Succeeded --> [*]
    FinalFailure --> [*]
    Cancelled --> [*]
```

At-most-once invocation отсутствует при retry. In-Memory accepted означает принятие в volatile очередь, не durable persistence и не успех handler. При аварии процесса оставшиеся события могут быть потеряны. Normal local dispatch без retry вызывается не более одного раза на принятый экземпляр в пределах одной жизни процесса; приложение может повторно публиковать тот же ID. Completion order не гарантируется при concurrency>1. При concurrency=1 FIFO относится к порядку принятия сообщений одной очередью, не глобальному времени событий. Retry держит слот worker до терминального результата, поэтому не создаёт дополнительную бесконечную delayed queue. Глобальный порядок между подписками отсутствует.

### 4.3. Failure model и конфигурация

Handler возвращает Success или нормализованный HandlerError с категорией Retryable/Permanent. Typed failures Blood преобразуются явно в binding-адаптере; не ловить trap/panic как обычную бизнес-ошибку, если среда не даёт безопасного способа. Не обещать продолжение процесса после compiler/runtime trap.

| Настройка | Предлагаемый default | Ограничение |
|---|---|---|
| queue_capacity | 64 deliveries | positive; max 65536, дополнительно лимит памяти |
| concurrency | 1 | 1..64 и общий admission cap по scheduler; максимум не обещает столько OS threads |
| max_attempts | 3 (включая первую попытку) | 1..10 |
| initial_backoff | 100 ms | >= 0 |
| max_backoff | 5 s | >= initial; saturating calculation |
| jitter | off в Core | опциональный injectable Random позднее |
| handler_timeout | off | cooperative/opt-in, не hard kill |
| shutdown_timeout | 10 s | кооперативная цель, фактический shutdown может ждать блокирующий handler |
| remote max payload | 1 MiB | на JSON bytes, настройка с лимитом |
| global pending budget | 4096 deliveries | configurable; на уровне Core count, не обещание строгого byte cap для произвольного T |

Retry policy: exponential backoff, `min(max_backoff, initial * 2^(attempt-1))`; для retry после первой попытки — initial. Для production-like сценариев можно использовать first-party schedule. Timeout не означает rollback внешнего эффекта; повтор после timeout только по явно выбранной политике. Ожидающие retry занимают execution slots. Параметры валидируются при startup. Если глобальный budget исчерпан — Rejected/Full; учитывать queued + in-flight, освобождать reservation ровно один раз. При переменном размере payload документация обязана раскрывать, что count-bound не гарантирует байтовую границу; дополнительный byte budget возможен только для payload с проверяемым size.

### 4.4. Lifecycle и остановка

Состояния Configuring -> Running -> Draining -> Stopped (или Failed). Start идемпотентно не создаёт вторую worker group: повторный вызов возвращает AlreadyRunning. Stop до start — определённая ошибка либо документированный no-op; повторный stop возвращает ранее зафиксированное состояние, а не запускает cleanup снова.

При graceful stop закрыть admission, закрыть входы после прекращения publisher-операций, позволить drain уже принятым сообщениям до deadline. Закрыть нужные outputs до ожидания заблокированных senders, отменить scopes, join tasks, освободить linear handles. Во время drain новые публикации возвращают Closed (включая publisher из handler); это документированное ограничение, а не каскадный drain всех возможных downstream событий. Cancelled means outcome unknown для внешних побочных эффектов. Отчёт: accepted/completed/failed/cancelled/not-drained и elapsed time. Не освобождать ресурсы, пока worker может к ним обращаться. На native blocking API hard deadline не гарантирован; вызывать принудительное завершение процесса может только хост-приложение.

### 4.5. Наблюдаемость

События observer: Enqueued, Rejected, Started, Retrying, Succeeded, Failed, Cancelled, Shutdown. Counters и gauge snapshot с bounded labels (event key, subscription id из статической топологии); EventId не использовать в metric labels. Timestamp/latency — monotonic clock для длительностей, UTC для envelope. Не логировать payload по умолчанию, не раскрывать credentials. Observer синхронный, быстрый и без блокирующего I/O в Core; любые внешние telemetry sinks используют отдельный bounded adapter. Если observer отказал — отдельный диагностический счётчик, не retry бизнес-handler. Первоначально Noop + Recording + простой log adapter; Prometheus/OTel export не блокирует релиз.

## 5. Public API: целевой контракт (псевдокод, не Blood-исходник)

API ниже описывает обязанности и семантику. Реальные имена, сигнатуры и effect rows утверждаются только после SP-01..SP-06. В API не закладывается универсальная функция, принимающая динамически произвольный effectful handler.

```text
# application composition (explicit, statically typed)
define OrderCreated { order_id, amount }
define key = EventKey("orders.created", 1)

bind static subscription "billing" to key / OrderCreated
  handler = Billing.HandleOrder
  concurrency = 4
  queue_capacity = 64
  retry = RetryPolicy(max_attempts = 3)

bind static subscription "notifications" to key / OrderCreated
  handler = Notifications.HandleOrder
  concurrency = 2

provide app-specific shareable services
run scoped local application with bindings:
  receipt = try_publish(key, OrderCreated(...))
  inspect receipt
  retry_selected(receipt.rejected, same_event_id) # explicit policy
  request_stop(drain = true)
  report = await_shutdown()
```

| Контракт | Назначение |
|---|---|
| EventKey / EventEnvelope<T> | Стабильная схема и payload |
| SubscriptionConfig | Явные лимиты и policy |
| TypedPublisher<T>.try_publish | Nonblocking acceptance receipt; сохранение запрещено без явного результата |
| try_publish_to(subscription, envelope) | Адресное повторение отклонённой доставки |
| StaticBinding / TypedRunner | Связка typed queue, handler service, policy, lifecycle |
| HandlerOutcome | Success / Retryable / Permanent; transport-independent |
| FailureSink / Observer | Typed service or explicit static wrapper |
| ShutdownReport | Терминальные количества и ошибки |
| Codec<T> | Pure encode/decode, только там, где необходим wire format |

Разработчик не должен вручную создавать OS threads или управлять каналами в типовом приложении. Однако composition root обязан явно предоставлять необходимые effects. Ожидается компактный quickstart (ориентир до 40 строк прикладной логики, без определения payload и imports), не искусственная метрика качества.

## 6. RabbitMQ adapter (P1, gated)

Кандидат: сторонний `infinitytmbots/amqp.blood` [S7]; каталог описывает его как экспериментальный. Его actual API, лицензия, безопасность, совместимость и гарантии не подтверждены в этой работе. Сначала проверить клиент на pinned commit. При отсутствии обязательных функций допускается адаптация подходящей библиотеки/FFI после review, либо перенос модуля в v0.2; не хранить fake ack.

### 6.1. Топология

- Direct durable exchange для event key/version (явный naming convention, значения валидировать).
- Durable очередь на стабильный SubscriptionId; binding по event key/version; два подписчика — две очереди; несколько consumers одного SubscriptionId конкурируют за одну очередь.
- Persistent messages, manual acknowledgements, bounded prefetch <= capacity + concurrency и настраиваемый лимит одновременно неподтверждённых публикаций.
- JSON envelope; strict decode, wire version 1, payload length cap; содержимое ошибок/credentials не публиковать в лог.
- Publisher confirms + mandatory flag; unroutable return учитывается отдельно от confirm. PublishReceipt: Confirmed / Unroutable / Rejected / Unknown (connection loss or confirm timeout). Confirm не означает обработку подписчиком.
- Consumer ACK только после успешного handler. NACK/reject при окончательной ошибке согласно стратегии DLQ. Delivery tag относится к channel generation; нельзя ACK старым tag на новом channel.

### 6.2. Подтверждения и повтор

Retries внутри живого delivery используют ту же policy Core; после исчерпания — reject без requeue в заранее сконфигурированную DLQ либо публикация в failure destination с подтверждением и только затем ACK исходного сообщения. Выбрать одну стратегию в ADR после SP-07. Для broker DLX отдельно проверить, какая гарантия реально поддерживается выбранным типом очереди/конфигурацией; не обещать безусловную durable DLQ.

При падении соединения unacked delivery может быть redelivered. Внутренний счётчик попыток v0.1 не обязан переживать restart, поэтому глобальный максимум доставок между рестартами не гарантирован. Для строгого durable attempt count нужен отдельный механизм, вне P1. Duplicates возможны; business idempotency остаётся приложению. При uncertain confirm автоматический повтор не выполняется молча: caller получает Unknown и решает по EventId.

Семантика at-least-once для успешно подтверждённых и маршрутизированных persistent сообщений при подходящей durable topology и условиях доступности broker, не end-to-end exactly-once. ACK не атомарен с внешней БД. Event payload, metadata и ack provenance проверяются до запуска обработчика. RabbitMQ официально различает consumer acknowledgements и publisher confirms [S8].

### 6.3. Reconnect и security

- bounded reconnect backoff; после reconnect создать новый channel generation, восстановить topology/consumers; не переносить delivery tags между поколениями.
- Отключённый адаптер публикует явный Unavailable/Unknown, не принимает unbounded буфер.
- Credentials из предоставленного config/secret, не в git; local demo использует непубличный Docker broker с loopback binding.
- TLS для remote deployments — только проверенный внешний backend/прокси и подтверждённые настройки; в pre-alpha нет обещания production security. Не использовать unaudited Blood crypto/TLS для реальных секретов [S5].
- Отдельный capability grant для .Net/.Clock/.Scheduler и иных фактически необходимых caps; не выдавать broad grants Core. Если нужен FFI, documented opt-in.

### 6.4. Gate приёмки RabbitMQ

1. Два процесса (publisher и consumer) получают один typed event.
2. Два subscription ids оба получают событие; consumers одной очереди конкурируют.
3. Confirmed publish, mandatory unroutable, nack и timeout/connection loss различимы.
4. Kill consumer перед ACK -> redelivery; приложение видит возможность повторного эффекта.
5. Временная handler error -> ограниченные локальные retries; постоянная -> установленный failure путь.
6. Reconnect и shutdown при unacked messages не приводят к stale ACK или потере подтверждённой доставки в рамках заявленной модели.
7. Prefetch и bounded publication window подтверждены под нагрузкой.
8. Malformed/oversized JSON/unknown schema отклоняются, не бесконечно requeue.
9. Чистая установка и интеграционные тесты воспроизводимы; ограничения документированы.

Если любой критический пункт не пройден — пакет не включается в published Core Preview.

## 7. Структура репозитория

Предлагаемый monorepo layout. Namespace/package name, точный синтаксис workspace members и расположение root файлов проверяются по pinned toolchain. Это целевая логическая структура, не существующий набор исходников.

```text
kinetiq/
  workspace.blood
  package.lock                     # если pinned toolchain генерирует на root
  README.md
  LICENSE
  CHANGELOG.md
  SECURITY.md
  CONTRIBUTING.md
  AGENTS.md
  docs/
    architecture.md
    semantics.md
    api.md
    quickstart.md
    transport-contract.md
    compatibility.md
    spikes.md
    benchmarks.md
    adr/
      0001-static-handler-bindings.md
      0002-backpressure.md
      0003-delivery-semantics.md
      0004-rabbitmq-gate.md
  pkg/
    contracts/
      package.blood
      envelope.blood
      event_key.blood
      errors.blood
      policy.blood
      receipt.blood
    core/
      package.blood
      routing.blood
      binding.blood
      local_queue.blood
      execution.blood
      lifecycle.blood
      retry.blood
      observer.blood
      transport.blood
      routing_tests.blood
      local_queue_tests.blood
      execution_tests.blood
      lifecycle_tests.blood
    testing/
      package.blood
      recording.blood
      fixtures.blood
      contract_tests.blood
    rabbitmq/                      # P1, только после SP-07
      package.blood
      codec.blood
      topology.blood
      publisher.blood
      consumer.blood
      reconnect.blood
      integration_tests.blood
  examples/
    hello_events/
      package.blood
      main.blood
    telemetry_pipeline/
      package.blood
      main.blood
    rabbitmq_demo/
      package.blood
      publisher.blood
      consumer.blood
      compose.yaml
  benchmarks/
    package.blood
    raw_channel.blood
    local_dispatch.blood
    fanout.blood
    overload.blood
    results/
  scripts/
    check.sh
    test.sh
    bench.sh
  .github/
    workflows/
      ci.yml
      broker.yml
      release.yml
```

Не дробить каждый компонент на самостоятельный package в MVP. contracts — pure (caps: []); core — минимальные caps, подтверждённые SP-06, без .Net/.Fs и hidden host access; testing — optional; rabbitmq — отдельно. Первый внешний dependency потребителя — core, который через workspace/Git-resolved dependencies подтягивает contracts. Проверить packaging внешним clean project до релиза. Если многопакетный Git layout несовместим с pinned version, объединить contracts+core в один пакет с namespace-модулями, не ломая основной дизайн.

## 8. Этапы реализации и контрольные точки

| Этап | Результат | Зависимости | Оценка (рабочие дни одного опытного разработчика) |
|---|---|---|---:|
| M0: исследование | SP-01..06, pinned env, ADRs, 2 минимальных прототипа | — | 3–5 |
| M1: contracts + routing | FR-01, FR-02, FR-04; purely typed standalone tests | M0 | 3–5 |
| M2: execution + local | FR-03/05/08; bounded workers, cancellation, drain | M1 | 5–8 |
| M3: reliability + telemetry | FR-06/07/09/10; retry, failure sink, observers | M2 | 4–6 |
| M4: transport seam + testing | FR-11/12; contract suite, external package smoke | M2/M3 | 2–4 |
| M5: benchmark + docs + core release | examples, performance baseline, CI, security doc, tag | M1..M4 | 3–5 |
| M6: RabbitMQ gate + adapter | SP-07, topology, integration suite, demo | M0, M4; параллельно M5 при готовности | 5–12+ |

Core: 20–33 рабочих дня (сумма M0–M5); RabbitMQ — дополнительно 5–12+ дней в зависимости от доступности клиента, могут частично пересекаться. Это rough estimate, не обязательство по сроку; breaking changes, ownership/compiler bugs могут увеличить его существенно. Не начинать адаптер до определения delivery semantics; раньше допускается короткий feasibility spike, пока Core проектируется.

### 8.1. Первый практический milestone (не весь релиз)

1. Закрепить toolchain; прочитать локальные `blood guide language/ownership/effects/concurrency/packages/testing` по нужным разделам и skill, поставляемый Blood.
2. Запустить `blood pkg search`, `blood map --sig` для существующих примитивов. Проверить package manifest на clean project.
3. Создать две типизированные подписки, positive-capacity channels и scoped runner с ручной статической композицией.
4. Прогнать compile-fail тест неправильного event type и тест shareable effectful handler.
5. Воспроизвести queue Full, retry и остановку при насыщенной очереди.
6. Зафиксировать actual public API и только затем писать остальной код.

## 9. Тестирование и критерии производительности

### 9.1. Матрица тестов

| ID | Сценарий | Приёмка |
|---|---|---|
| T01 | Typed routing / wrong payload | compile-positive и compile-negative fixture; неправильный тип отклоняется |
| T02 | fan-out 2 подписки | обе получают ровно 1 принятый экземпляр |
| T03 | competing workers | 10000 доставок без retry: ровно 10000 терминальных success; ни одного дубликата dispatch |
| T04 | очередь 8, consumers halted | первые 8 accepted, следующий Full, память не накапливается скрыто |
| T05 | fan-out при одной полной очереди | receipt Partial, статусы корректны; retry адресный не повторяет успешную подписку |
| T06 | 3 попытки: 2 ошибки, затем success | 3 вызова, 2 retries, 1 terminal result, стабильный event_id |
| T07 | permanent failure / exhaustion | 1 terminal failure; sink failure отражён; нет бесконечного цикла |
| T08 | остановка во время заполнения/idle/retry | не зависает в кооперативной модели; результаты и cancellations учтены |
| T09 | cooperative deadline | Cancelled не считается rollback; никакого требования убить arbitrary blocking I/O |
| T10 | неизвестный route/version | явный NoRoute/UnsupportedSchema; handler не вызывается |
| T11 | memory/handle stress | после завершения все linear resources закрыты; repeated runs не показывают монотонного роста retained allocations; результаты измерены |
| T12 | observability | counters reconcile для каждой подписки; enqueue/terminal labels ограничены регистрацией |
| T13 | concurrent publish/stop | accepted или rejected, ни одного silent loss в graceful local модели |
| T14 | capability / packaging | Core работает в чистом внешнем проекте с минимальными grants; не требует .Net/.Fs |
| T15 | ordering | concurrency=1: FIFO принятой очереди; concurrency>1: не требовать completion order |
| T16 | remote P1 | все 9 сценариев §6.4, независимо от Core CI |

Reconciliation в спокойном состоянии: для accepted delivery ровно один terminal outcome (success/failure/cancelled), attempts >= 1 для запущенного delivery; at-most local loss при аварии процесса вне гарантии. During run: accepted = queued + in_flight/retry_wait + terminal при согласованном snapshot. Rejected не входит в accepted. Измерять attempts отдельно от logical deliveries и publications.

VM deterministic tests с виртуальным временем — для policy/state-machine при поддержке возможностей; native tests с реальными PoolTasks — для races, memory, scheduler starvation и shutdown. Compile-negative fixtures отдельным скриптом проверяют ожидаемый класс diagnostic, а не точный текст. При возможности добавить модель tiny topology через `verify` (capacity 1–2, два publisher, два workers, shutdown); модель не заменяет реальный runtime test. CI с независимыми fresh runs для concurrency; incremental test caching не должен скрывать stress test.

### 9.2. Бенчмарки

На одной машине и одной версии toolchain сравнить:

| Профиль | Нагрузки |
|---|---|
| Raw baseline | непосредственно стандартный bounded Channel с тем же payload, consumers, completion semantics |
| Core single consumer | 1 publisher/1 worker; 64B, 1KiB, 16KiB |
| Concurrent | 1/2/4/8 workers; matching raw benchmark |
| Fan-out | 1, 2, 4 subscriptions, отдельно считать deliveries/s и payload copy cost |
| Saturation | producer быстрее consumer; заполнение, rejection rate, bounded memory |
| Retry | 1%/10% искусственных отказов; измерять без смешения latency от backoff |
| Broker (P1) | durable/persistent, confirm, manual ACK; отдельные от локальных результаты |

Метрики: events/s, deliveries/s, p50/p95/p99 end-to-end latency для успешно обработанных, enqueue latency, CPU, peak RSS, alloc count/bytes если tooling надёжно доступен, refusal/failure count. Не сравнивать accepted enqueue throughput с успешно обработанным baseline. Warmup 5 s, >= 5 независимых measured runs по 20 s (или опубликованная и обоснованная альтернативная методика), median/range; фиксировать hardware, OS, CPU/core count, compiler, optimization flags, payload sizes, queue concurrency, clock overhead и commit. Сохранять raw JSON/CSV и команды.

Порог выхода v0.1 — корректность, воспроизводимость, отсутствие silent drop/дедлока в тестируемом режиме и опубликованное сравнение. Ориентир оптимизации (не измеренный результат и не маркетинговое обещание): ≥ 70% throughput raw channel в сопоставимом single-handler сценарии без I/O; при недостижении — профилирование, ADR с объяснением и решение владельца перед performance claims. Фиксированный target events/sec не назначать до измерений. Bounded count не равен фиксированному RSS, особенно с большими payload, копиями, stacks и runtime caches.

## 10. Release QA, установка и Definition of Done

- macOS arm64 и Linux x86_64: required test matrix; сначала проверить toolchain release requirements. Linux arm64 — best effort, Windows/Wasm не заявлены.
- Зафиксированная версия Blood, lockfile; `blood check`, `blood test`, `blood build`, запуск примеров, lint/bench commands сверены с pinned CLI; fresh checkout CI.
- Нативные concurrency/stress тесты проходят, deterministic/pure тесты проходят, compile-negative fixtures ожидаемо падают; нет flaky тестов, скрывающих реальные ошибки.
- Core published package устанавливается в независимом проекте через Git tag. В README — фактически проверенная команда для выбранного имени/путей и caps. Пакет не запрашивает сетевые capabilities для локального запуска.
- README на английском: problem, quickstart, working API, architecture, delivery guarantees, limitations, benchmark links, install, license, contribution. Examples: hello fan-out, telemetry pipeline с overload/retry; distributed demo только после P1 gate. Публичный пример blockchain опционален, не блокирует релиз.
- CHANGELOG, release notes, compatibility matrix, SECURITY.md, минимальный CONTRIBUTING и issue templates.
- Никаких fake adapters, TODO на critical path или непроверенных примеров, обозначенных как рабочие.
- Проверить лицензии всех зависимостей, отсутствие секретов в тестовых файлах, минимальные grants, advisories pinned compiler/clients. Не использовать untrusted payload/production secrets до hardening.
- Тег `v0.1.0` относится к релизу Framework; не путать с Blood `v0.0.28`. API может меняться до 1.0; compatibility policy указана явно.
- Release owner отдельно подписывает: Core checklist complete, benchmark receipt available, RabbitMQ included/excluded with reason, known limitations disclosed.

## 11. Реестр рисков и ADR

| Риск | Воздействие | Мера |
|---|---|---|
| Blood pre-alpha / обновление языка | Блокировка сборки, breaking changes | Pin + compatibility CI, spike, отдельные upgrade commits, следить за security advisories |
| Effectful callback ограничения | Предполагаемый fluent API невозможен | Static runner/service bindings; отказаться от dynamic registry |
| Channel ownership / fan-out | Копии, ограничения linear payload | Explicit move/clone policy, typed fixtures, benchmark fan-out |
| Scheduler starvation | Дедлок, высокий RSS | Малые worker limits, bounded queue, no blocking publish in worker, native saturation tests |
| Cancellation не preemptive | Shutdown timeout не жёсткий | Cooperative contract, cancellation tests, documented host responsibility |
| Незрелый AMQP client | Срыв distributed demo | Independent SP-07 gate, Core Preview fallback |
| Partial publish / retry duplication | Повторные побочные эффекты | Пер-subscription receipt, addressable retry, стабильный ID, docs об idempotency |
| Слишком широкий проект | Задержка релиза | P0/P1 scope freeze, no distributed engine / DSL / actor system |
| Нет подтверждённого спроса | Риск низкого adoption | Публичное issue/RFC после working quickstart, feedback от 3–5 внешних разработчиков как цель, не условие технической готовности |

ADR решения: static topology, fail-fast admission, volatile local transport, explicit retry semantics, broker-specific guarantees и staged remote release. Зафиксировать причины, альтернативы и условия пересмотра.

## 12. Источники и статус проверки (01.01.2027)

Ниже первичные источники по возможностям языка и брокера, а также каталог кандидата AMQP. Использованы для проверки ограничений, не для утверждения, что будущий фреймворк работает.

- [S1] Blood public repo: https://github.com/anomalyco/blood ; latest release при проверке: https://github.com/anomalyco/blood/releases/tag/v0.0.28 ; security: https://github.com/anomalyco/blood/security
- [S2] Effects/errors: https://github.com/anomalyco/blood/blob/dev/docs/guide/effects.md
- [S3] Concurrency: https://github.com/anomalyco/blood/blob/dev/docs/guide/concurrency.md ; lifecycle: https://github.com/anomalyco/blood/blob/dev/docs/style.md
- [S4] Package/workspace/capabilities: https://github.com/anomalyco/blood/blob/dev/docs/guide/packages.md ; upgrade/pin: https://github.com/anomalyco/blood/blob/dev/docs/guide/upgrading.md
- [S5] Official examples/JSON/TLS/ownership warnings: https://github.com/anomalyco/blood ; guides: https://github.com/anomalyco/blood/blob/dev/docs/guide/README.md
- [S6] Stock packages: https://github.com/anomalyco/blood/blob/dev/pkg/README.md ; official Blood skill: https://github.com/anomalyco/blood/blob/dev/skills/blood/SKILL.md
- [S7] AMQP candidate directory: https://useblood.dev/projects/ ; https://github.com/awesome-blood/awesome-blood ; candidate repository (requires direct review during SP-07): https://github.com/infinitytmbots/amqp.blood
- [S8] RabbitMQ consumer acknowledgements and publisher confirms: https://www.rabbitmq.com/docs/confirms

Не проверены локальным компилятором: proposed signatures, shareability конкретных пользовательских типов, package layout, точные command flags, поддержка выбранным AMQP-клиентом всех возможностей, производительность. Все они вынесены в spike/gate. Никаких измерений производительности в данном ТЗ не проводилось.

**Итог v0.1.0:** небольшой проверяемый typed local event-processing engine с ясной моделью доставки, bounded execution, отказами и измеримыми overhead; распределённый адаптер добавляется только если готов. Это фундамент, на который затем можно наращивать transport integrations и Dataflow API, не превращая первый релиз в универсальную распределённую платформу.
