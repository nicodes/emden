"""Hand-written descriptions for the generated API reference.

Signatures, fields and source links come from the Goose source. Each entry here adds the
summary, parameters, return value and errors. The generator fails when a public item has no
entry or an entry names an item that no longer exists, so the reference cannot drift silently.
Overloads are keyed `name#n` in source order across src/world, query, commands, changes,
spatial, bulk and each. Each entry may set `id` to name its anchor.
"""

GROUPS = [
    ("world-entities", "World and entities", "Create a world, spawn and despawn entities, and validate handles.",
     ["Status", "Entity", "Outcome", "World", "world", "reset", "entity_count", "capacity#1", "entity_status", "is_alive",
      "spawn#1", "spawn#2", "despawn"]),
    ("components-stores", "Components and stores", "Typed component columns and the operations on one entity's components.",
     ["Store", "store", "count#1", "has", "read", "insert", "replace", "remove"]),
    ("queries-selections", "Queries and selections", "Walk one store, join two, or select typed projections with presence filters.",
     ["Query", "query", "join", "next#1", "next#2", "Presence", "NoFilters", "Selection", "select#1", "select#2", "next#3"]),
    ("change-tracking", "Change tracking", "Bounded per-store histories read by independent cursors.",
     ["ChangeKind", "Change", "ChangeStart", "ChangeCursor", "ChangeOutcome", "changes", "next_change"]),
    ("commands", "Command queues", "A bounded FIFO queue of caller-defined commands and a flush that applies them.",
     ["Queue", "Dequeued", "queue", "count#2", "capacity#2", "enqueue", "dequeue", "flush"]),
    ("spatial-index", "Spatial index", "A uniform grid over integer positions with rectangle, radius and point walks.",
     ["Spatial", "SpatialCursor", "SpatialHit", "spatial", "spatial_count", "spatial_capacity", "spatial_clear",
      "spatial_insert", "spatial_area", "spatial_near", "spatial_next", "spatial_at"]),
    ("bulk-operations", "Bulk operations", "Snapshot and remove entities in one call.",
     ["collect", "despawn_all", "despawn_where", "despawn_many"]),
    ("in-place-walks", "In-place walks", "Visit components of one, two or three stores through writable references.",
     ["each#1", "each#2", "each#3", "pack"]),
]

D = {}

def add(key, summary, params=(), returns=None, errors=None, note=None, id=None):
    D[key] = dict(summary=summary, params=list(params), returns=returns, errors=errors, note=note, id=id)

# World and entities
add("Status", "The result code every fallible operation returns. `Ok` is success. See the status table for what each code means in each operation.")
add("Entity", "A handle to one entity: the owning world's ID, the slot, and the slot's generation. Handles are small values you can copy and compare with `==`. A handle stays valid until its entity is despawned or its world is reset.")
add("Outcome", "A status plus an entity. `spawn`, queries, `flush` and `spatial_at` use it. `entity` is meaningful only when `status` is `Ok`.")
add("World", "The caller-owned container: the entity slot table plus the schema struct `S`, which holds one `Store<T>` per component column. Reach a store as `world.stores.<column>`. Keep a world in a variable you own; it embeds runtime-sized storage and cannot be indexed from an array.")
add("world", "Construct a world. Call it as `world<Schema>(owner, capacity) { Schema { ... } }`; the trailing block builds the schema value, one `store<T>` per column. Every store must be built with the same entity capacity as the world, or construction asserts.",
    [("owner", "Nonzero world ID, stored in every handle the world issues. Unique among worlds whose handles can still be in use."),
     ("capacity", "Maximum simultaneous entities (and slots). Fixed at construction; at most 4294967295.")],
    returns="The new world. All storage is allocated now.", errors="Asserts on a zero owner, a negative or oversized capacity, or a store whose entity capacity differs from `capacity`.")
add("reset", "Empty the world and all of its stores and histories, and re-key it to a fresh owner. Handles, change cursors and queries from before the reset report `WrongWorld`. Storage is reused, not reallocated.",
    [("fresh_owner", "Nonzero and different from the current owner.")], returns="`Status`.", errors="`WrongWorld` when `fresh_owner` is zero or equals the current owner (nothing changes).")
add("entity_count", "The number of live entities.", returns="`i64`.")
add("capacity#1", "The world's entity capacity.", returns="`i64`.", id="fn-capacity-world")
add("entity_status", "Check a handle against the world without touching components.", [("entity", "The handle to check.")],
    returns="`Ok` for a live entity.", errors="`WrongWorld` when the handle names another world (or one from before a reset). `StaleEntity` when the slot is out of range, dead, or has a newer generation.")
add("is_alive", "True when `entity_status` is `Ok`.", returns="`bool`.")
add("spawn#1", "Create an empty entity. It takes a free slot if one exists, otherwise the next unused slot.",
    returns="`Outcome` with the new handle.", errors="`Capacity` when every slot is in use.", id="fn-spawn")
add("spawn#2", "Create an entity with several components at once. `B` is a struct whose field names match store columns and whose field types match those stores' component types. Everything is checked before anything is written.",
    [("bundle", "A struct value. Each field becomes that column's component.")],
    returns="`Outcome` with the new handle.", errors="`InvalidBundle` when a field name matches no store. `Capacity` when the world or any named store is full. The world is unchanged on failure.", id="fn-spawn-bundle")
add("despawn", "Remove every component of the entity and free its slot. The slot's generation increases, so every earlier handle to it goes stale. Open queries are invalidated. Each removed component is recorded in that store's history.",
    returns="`Status`.", errors="`WrongWorld`, `StaleEntity`.", note="A slot whose generation reaches the 32-bit maximum is retired and never reused.")

# Components and stores
add("Store", "A sparse set holding one component type: a sparse index from entity slot to row, plus packed arrays of slots and values, and an optional change ring. Use fixed-size component values. `bool` works as a tag component.")
add("store", "Construct one component column. Call it inside the `world` schema block.",
    [("entity_capacity", "Must equal the world's capacity. The sparse index reserves four bytes per slot."),
     ("capacity", "Maximum rows (entities with this component). At most `entity_capacity`; use less for rare components."),
     ("change_capacity", "Length of the change history ring. 0, the default, disables tracking.")],
    returns="The `Store<T>`.", errors="Asserts when `capacity` exceeds `entity_capacity` or any argument is negative.")
add("count#1", "The number of rows: entities that currently have this component.", returns="`i64`.", id="fn-count-store")
add("has", "True when the entity is live in this world and has the component. False for any invalid handle or store.", returns="`bool`.")
add("read", "Copy the entity's component into a variable you own. `out` is untouched on failure.", [("out", "Destination variable.")],
    returns="`Status`.", errors="`WrongWorld`, `StaleEntity`, `Missing` when the entity lacks the component.")
add("insert", "Add a component the entity does not have yet. Invalidates open queries and records `Added`.",
    returns="`Status`.", errors="`WrongWorld`, `StaleEntity`, `AlreadyPresent`, `Capacity` when the store is full.")
add("replace", "Overwrite an existing component. It takes a `const` world: it is not a structural change, so open queries stay valid. Records `Updated`.",
    returns="`Status`.", errors="`WrongWorld`, `StaleEntity`, `Missing`.")
add("remove", "Delete one component, keeping the entity alive. Moves the store's last row into the gap. Invalidates open queries and records `Removed`.",
    returns="`Status`.", errors="`WrongWorld`, `StaleEntity`, `Missing`.")

# Queries
add("Query", "A cursor over one store (`query`) or two (`join`). Pass the same stores to every `next`. Structural changes to the world invalidate it.")
add("query", "Start a walk over every entity that has the component, in the store's row order.", returns="A `Query` cursor.",
    errors="A cursor built from a store of another world reports `WrongWorld` on `next`.")
add("join", "Start a walk over entities that have both components. It drives from whichever store has fewer rows and checks the other's sparse index.", returns="A `Query` cursor.")
add("next#1", "Advance a single-store query.", returns="`Outcome`: `Ok` with the entity, or `Done` at the end.",
    errors="`WrongWorld`, `Invalidated` (the world changed structurally since the cursor began), `WrongQuery` (wrong store, or the cursor is a join).", id="fn-next-query")
add("next#2", "Advance a join. Pass the same two stores, in the same order, as `join`.", returns="`Outcome`: `Ok` with the entity, or `Done`.",
    errors="`WrongWorld`, `Invalidated`, `WrongQuery`.", id="fn-next-join")
add("Presence", "A filter value for a selection: `With` requires the store's component, `Without` requires its absence.")
add("NoFilters", "An empty filter struct. `select<R>(world)` uses it.")
add("Selection", "A cursor produced by `select`. `R` is the projection struct and `F` the filter struct; both name stores by field name.")
add("select#1", "Select every entity that has all of the projection's components. `R` is a struct whose field names and types match stores in the world.", returns="A `Selection<R, NoFilters>`.",
    errors="A field that matches no store makes every `next` report `WrongQuery`.", id="fn-select")
add("select#2", "Select with filters. `F` is a struct whose field names match stores and whose values are `Presence.With` or `Presence.Without`. Driven from the smallest required store.", [("filters", "A filter struct value.")],
    returns="A `Selection<R, F>`.", errors="A filter field that matches no store makes every `next` report `WrongQuery`.", id="fn-select-filtered")
add("next#3", "Advance a selection: copy the matching entity's projection fields into `values` and return the entity.", [("values", "Projection variable to fill. Untouched unless the result is `Ok`.")],
    returns="`Outcome`: `Ok` with the entity, or `Done`.", errors="`WrongWorld` (also after `reset`), `Invalidated`, `WrongQuery`.", id="fn-next-selection")

# Changes
add("ChangeKind", "What happened to a component: `Added` (insert or bundle spawn), `Updated` (replace), `Removed` (remove or despawn).")
add("Change", "One history record: the kind and the entity handle (with the generation it had at the time). Read the current value from the store.")
add("ChangeStart", "Where a new cursor begins: `Now` (the current end of history) or `Oldest` (the oldest retained change).")
add("ChangeCursor", "One reader's position in one store's history. Cursors are plain values; copy one to fork a reader. Each advances independently.")
add("ChangeOutcome", "A status plus the next `Change`.")
add("changes", "Create a cursor for a store.", [("start", "`ChangeStart.Now` by default.")], returns="A `ChangeCursor`.")
add("next_change", "Read the next change.", returns="`ChangeOutcome`: `Ok` with a change, or `Done` when caught up.",
    errors="`ChangesLost` (the ring overwrote changes the cursor had not read), `ChangeTrackingDisabled` (store built with `change_capacity` 0), `WrongWorld` (after `reset`), `WrongQuery` (cursor belongs to another store).")

# Commands
add("Queue", "A bounded ring buffer of commands of any type `T`. Allocated at construction.")
add("Dequeued", "The result of `dequeue`: `Item { value }` or `Empty`.")
add("queue", "Construct a queue.", [("capacity", "Maximum pending commands.")], returns="The `Queue<T>`.", errors="Asserts on a negative capacity.")
add("count#2", "The number of pending commands.", returns="`i64`.", id="fn-count-queue")
add("capacity#2", "The queue's capacity.", returns="`i64`.", id="fn-capacity-queue")
add("enqueue", "Append a command.", returns="`Status`.", errors="`Capacity` when the queue is full.")
add("dequeue", "Remove and return the oldest command. Match on the result.", returns="`Dequeued<T>`.")
add("flush", "Apply the commands that are pending at entry, oldest first. `Apply` is a function named at the call site: `flush(state, queue, apply)`. It receives the state and one command and returns an `Outcome`. A failed command does not stop the flush. Commands enqueued while it runs stay queued for the next flush.",
    [("state", "Passed to `Apply`; usually the world."), ("Apply", "`fn(state: W&, command: T) -> Outcome`, passed by name.")],
    returns="An `Outcome` list, one per applied command, in order.")

# Spatial
add("Spatial", "A uniform grid over integer coordinates. It stores entity handles with the position they were inserted at and never reads component storage. Rebuild by clearing and inserting.")
add("SpatialCursor", "A walk over a rectangle or a radius. Invalidated when the index is cleared or inserted into.")
add("SpatialHit", "A status with the entity and the position it was indexed at.")
add("spatial", "Construct an index over `0..width` by `0..height` in square cells of side `cell`. Positions outside the area clamp to the nearest edge cell for lookup but keep their real coordinates for the exact tests.",
    [("width, height", "Area size in position units."), ("cell", "Cell side. Larger cells mean fewer cells and more per-cell checks."), ("capacity", "Maximum entries.")],
    returns="The `Spatial`.", errors="Asserts unless width, height and cell are positive and capacity is not negative.")
add("spatial_count", "The number of entries.", returns="`i64`.")
add("spatial_capacity", "The entry capacity.", returns="`i64`.")
add("spatial_clear", "Forget every entry, keeping the storage. Invalidates walks in progress.")
add("spatial_insert", "Index an entity at (x, y). The same entity may be inserted more than once. Invalidates walks in progress.", returns="`Status`.", errors="`Capacity` when the index is full.")
add("spatial_area", "Start a walk over the inclusive rectangle `x0..=x1` by `y0..=y1`. An empty rectangle yields `Done` at once.", returns="A `SpatialCursor`.")
add("spatial_near", "Start a walk over entries within `radius` of (x, y), inclusive, by exact squared distance.", returns="A `SpatialCursor`.")
add("spatial_next", "The next live entity of the walk. Entries whose entity was despawned are skipped. The order is unspecified.", returns="`SpatialHit`: `Ok` with entity and position, or `Done`.",
    errors="`Invalidated` (index rebuilt or inserted into since the walk began), `WrongWorld` (an entry belongs to another world).")
add("spatial_at", "The first live entity indexed exactly at (x, y).", returns="`Outcome`: `Ok`, or `Missing` when nothing is there.", errors="`Invalidated` and `WrongWorld` as `spatial_next`.")

# Bulk
add("collect", "Append the entities that have a component to a list you own, in storage order. The list is a snapshot, so you can spawn and despawn while walking it; check `is_alive` for entries an earlier step removed.",
    [("out", "An `Entity[..]` with the capacity you want; entries are appended.")], returns="`Status`.", errors="`Capacity` when `out` filled before every entity fit (what fit is kept). `WrongWorld`.")
add("despawn_all", "Despawn every entity that has a component in the store.", returns="How many were despawned (`i64`); 0 for a store of another world.")
add("despawn_where", "Despawn every entity whose component satisfies a predicate. `Predicate` is a function named at the call site: `despawn_where(world, store, predicate)`.",
    [("Predicate", "`fn(value: T) -> bool`, passed by name.")], returns="How many were despawned (`i64`).")
add("despawn_many", "Despawn each live entity in a list. Stale handles are skipped.", [("entities", "A slice of handles, e.g. `list[..]`.")], returns="How many were despawned (`i64`).")

# In-place walks
add("each#1", "Visit every component in one store through a writable reference. The block cannot reach the world, so it cannot spawn, despawn or insert, and nothing can invalidate the walk. A store with change tracking records `Updated` for every visited entity, because the block may have written.",
    [("block", "Trailing block taking one `T&`: `each(world, world.stores.position) { p => p.x += 1; }`.")],
    returns="Nothing. A store of another world is skipped.", id="fn-each-1")
add("each#2", "Visit the components of every entity that has both stores, through writable references, driving from the store with fewer rows. No handle, status or sparse lookup per component. Change tracking records `Updated` for both stores' visited entities. The two stores must be different.",
    [("block", "Trailing block taking `A&, B&` in argument order: `each(world, positions, velocities) { p, v => p.x += v.x; }`.")],
    returns="Nothing. A store of another world is skipped.", id="fn-each-2")
add("each#3", "Visit the components of every entity that has all three stores, through writable references, driving from the store with the fewest rows. Change tracking records `Updated` for each tracked store's visited entities. The three stores must be different.",
    [("block", "Trailing block taking `A&, B&, C&` in argument order.")],
    returns="Nothing. A store of another world is skipped.", id="fn-each-3")
add("pack", "Put the entities that have both components first in both stores, in the same order, so the two-store `each` walks both columns linearly with no sparse lookup. Despawns and removals shuffle the rows of each store separately; `pack` restores the alignment in one pass. It moves rows only: no component value, entity or change record is touched. It bumps the world revision, so open cursors report `Invalidated`.",
    [("first", "The first store."), ("second", "The second store, different from the first.")],
    returns="`true` when every entity of the smaller store is also in the larger, the case where `each` takes the linear walk; `false` when it does not, or when a store belongs to another world.", id="fn-pack")
