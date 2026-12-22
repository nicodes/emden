import emden from "nicodes/emden@v0.3.0";

struct Position { x: i32, y: i32 }
struct Schema { position: emden::Store<Position> }

fn main() {
    // Owner ID 1, room for 4 entities; the Position store holds up to 4 rows.
    var world = emden::world<Schema>(1, 4) { Schema { emden::store<Position>(4, 4) } };

    let first = emden::spawn(world).entity;
    print("alive: ", emden::is_alive(world, first), ", entities: ", emden::entity_count(world));

    // Despawning frees the slot. The next occupant gets a new generation, so the old handle goes stale.
    assert(emden::despawn(world, first) == emden::Status.Ok);
    let second = emden::spawn(world).entity;
    print("same slot: ", first.slot == second.slot, ", same generation: ", first.generation == second.generation);
    print("old handle: ", emden::entity_status(world, first));
    print("new handle: ", emden::entity_status(world, second));

    // reset empties the world and needs a fresh owner ID, so handles from before it are rejected.
    print("reset with the same owner: ", emden::reset(world, 1));
    print("reset with a new owner: ", emden::reset(world, 2));
    print("pre-reset handle: ", emden::entity_status(world, second));

    // A full world reports Capacity instead of growing.
    for i in 4 { emden::spawn(world); }
    print("fifth spawn: ", emden::spawn(world).status);
}
