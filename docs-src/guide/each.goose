import emden from "nicodes/emden@v0.3.0";

struct Position { x: f32, y: f32 }
struct Velocity { x: f32, y: f32 }
struct Frozen { reason: i32 }
struct Schema {
    position: emden::Store<Position>,
    velocity: emden::Store<Velocity>,
    frozen:   emden::Store<Frozen>,
}
struct Body { position: Position, velocity: Velocity }

fn main() {
    var world = emden::world<Schema>(1, 8) {
        Schema { emden::store<Position>(8, 8), emden::store<Velocity>(8, 8), emden::store<Frozen>(8, 2) }
    };
    for i: i32 in 5 {
        let body = emden::spawn(world, Body { Position { i * 10, 0 }, Velocity { 1, 2 } }).entity;
        if i % 2 == 1 { emden::insert(world, world.stores.frozen, body, Frozen { i }); }
    }
    // One component: every holder, through a writable reference.
    var total: f32 = 0;
    emden::each(world, world.stores.position) { position => total += position.x; };
    print("sum of x: ", total);

    // Two components: only entities that have both. The block writes straight into the store.
    emden::each(world, world.stores.position, world.stores.velocity) { position, velocity =>
        position.x += velocity.x;
        position.y += velocity.y;
    };

    // Three: here the entities that are also frozen (the smallest store drives the walk).
    var hits = 0;
    emden::each(world, world.stores.position, world.stores.velocity, world.stores.frozen) { position, velocity, frozen =>
        hits++;
        print("frozen ", frozen.reason, " at x=", position.x, " y=", position.y);
    };
    print("frozen walked: ", hits);

    // Despawns and removals move rows in each store separately. `pack` puts the entities that have both components
    // first, in the same order, so the two-store walk above runs linearly. It returns true when it can.
    print("packed: ", emden::pack(world, world.stores.position, world.stores.velocity));
}
