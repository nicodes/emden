import emden from "nicodes/emden@v0.3.0";

struct Health { points: i32 }
struct Schema { health: emden::Store<Health> }
struct Unit { health: Health }

// The structural edits this game queues. Any type works as a command.
enum Edit {
    Spawn { points: i32 },
    Despawn { entity: emden::Entity },
}

// The apply function: one command in, one Outcome out.
fn apply(world: emden::World<Schema>&, edit: Edit) -> emden::Outcome {
    return match edit {
        Spawn command => emden::spawn(world, Unit { Health { command.points } }),
        Despawn command => emden::Outcome { status: emden::despawn(world, command.entity), .. },
    };
}

fn main() {
    var world = emden::world<Schema>(1, 2) { Schema { emden::store<Health>(2, 2) } };
    let veteran = emden::spawn(world, Unit { Health { 5 } }).entity;
    var queue = emden::queue<Edit>(4);

    // Queue edits during a pass, apply them together afterwards, in order.
    emden::enqueue(queue, Edit.Spawn { 1 });
    emden::enqueue(queue, Edit.Spawn { 2 });                  // no room: the world holds 2 entities
    emden::enqueue(queue, Edit.Despawn { veteran });
    emden::enqueue(queue, Edit.Despawn { veteran });          // already gone by the time it runs
    print("queued: ", emden::count(queue), " of ", emden::capacity(queue));
    print("enqueue when full: ", emden::enqueue(queue, Edit.Spawn { 3 }));

    let results = emden::flush(world, queue, apply);
    for result, index in results { print("command ", index, ": ", result.status); }
    print("queued after flush: ", emden::count(queue), ", entities: ", emden::entity_count(world));
}
