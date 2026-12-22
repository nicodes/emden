import emden from "nicodes/emden@v0.3.0";

struct Position { x: i32 }
struct Velocity { x: i32 }
struct Name { id: i32 }
struct Schema {
    position: emden::Store<Position>,
    velocity: emden::Store<Velocity>,
    name:     emden::Store<Name>,
    frozen:   emden::Store<bool>,
}
struct Mover { position: Position, velocity: Velocity, name: Name }
struct Body { position: Position, velocity: Velocity, name: Name }

// Which stores a selection must have (field names match stores) and which presence filters apply.
struct Filters { frozen: emden::Presence }

fn main() {
    var world = emden::world<Schema>(1, 8) {
        Schema { emden::store<Position>(8, 8), emden::store<Velocity>(8, 8), emden::store<Name>(8, 8), emden::store<bool>(8, 8) }
    };
    for id: i32 in 4 {
        let body = emden::spawn(world, Body { Position { id * 10 }, Velocity { id }, Name { id } }).entity;
        // Entity 3 gets a Frozen tag.
        if id == 3 { emden::insert(world, world.stores.frozen, body, true); }
    }
    // One more entity has a position but no velocity.
    let loose = emden::spawn(world).entity;
    emden::insert(world, world.stores.position, loose, Position { 99 });

    // query: one store. join: both stores, driving from the smaller one.
    var all = emden::query(world, world.stores.position);
    var positions = 0;
    while emden::next(world, all, world.stores.position).status == emden::Status.Ok { positions++; }
    var both = emden::join(world, world.stores.position, world.stores.velocity);
    var joined = 0;
    while emden::next(world, both, world.stores.position, world.stores.velocity).status == emden::Status.Ok { joined++; }
    print("positions: ", positions, ", position + velocity: ", joined);

    // select: copies every projection field into one value and returns the entity.
    var moving = emden::select<Mover>(world, Filters { emden::Presence.Without });
    var row = Mover { Position { 0 }, Velocity { 0 }, Name { 0 } };
    while true {
        let result = emden::next(world, moving, row);
        if result.status != emden::Status.Ok { print("selection ended: ", result.status); break; }
        print("mover ", row.name.id, " at x=", row.position.x, " speed ", row.velocity.x);
        // Replacing a value is allowed while a cursor is open.
        emden::replace(world, world.stores.position, result.entity, Position { row.position.x + row.velocity.x });
    }

    // Structural changes invalidate open cursors; start a new query afterwards.
    var stale = emden::query(world, world.stores.position);
    emden::despawn(world, loose);
    print("after despawn: ", emden::next(world, stale, world.stores.position).status);
}
