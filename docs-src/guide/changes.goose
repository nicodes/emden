import emden from "nicodes/emden@v0.3.0";

struct Position { x: i32 }
struct Schema { position: emden::Store<Position> }

fn drain(world: const emden::World<Schema>&, cursor: emden::ChangeCursor&, label: const u8[:]) {
    while true {
        let record = emden::next_change(world.stores.position, cursor);
        if record.status == emden::Status.Done { print(label, ": caught up"); return; }
        if record.status != emden::Status.Ok { print(label, ": ", record.status); return; }
        print(label, ": ", record.change.kind, " slot ", record.change.entity.slot);
    }
}

fn main() {
    // The third argument turns on history: the store remembers its last 3 changes.
    var world = emden::world<Schema>(1, 4) { Schema { emden::store<Position>(4, 4, 3) } };
    let entity = emden::spawn(world).entity;

    // Cursors start at the current end of history and advance independently.
    var render = emden::changes(world.stores.position);
    var audit = emden::changes(world.stores.position);

    emden::insert(world, world.stores.position, entity, Position { 1 });
    emden::replace(world, world.stores.position, entity, Position { 2 });
    drain(world, render, "render");

    emden::remove(world, world.stores.position, entity);
    emden::insert(world, world.stores.position, entity, Position { 3 });
    // The audit cursor is now four changes behind a three-change history.
    drain(world, audit, "audit");

    // Recover: rebuild your snapshot, then subscribe again (or start from the oldest retained change).
    var recovered = emden::changes(world.stores.position, emden::ChangeStart.Oldest);
    drain(world, recovered, "recovered");
    drain(world, render, "render");
}
