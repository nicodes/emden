import emden from "nicodes/emden@v0.3.0";

struct Health { points: i32 }
struct Marker { tag: i32 }
struct Schema { health: emden::Store<Health>, marker: emden::Store<Marker> }
struct Unit { health: Health, marker: Marker }

fn exhausted(health: Health) -> bool { return health.points <= 0; }

fn main() {
    var world = emden::world<Schema>(1, 16) { Schema { emden::store<Health>(16, 16), emden::store<Marker>(16, 16) } };
    for i: i32 in 10 { emden::spawn(world, Unit { Health { i % 3 }, Marker { i } }); }

    // collect snapshots entities so you can spawn and despawn while you walk the list.
    var snapshot: emden::Entity[..] = [..16];
    print("collect: ", emden::collect(world, world.stores.health, snapshot), ", ", snapshot.len, " entities");
    var tiny: emden::Entity[..] = [..4];
    print("collect into a short list: ", emden::collect(world, world.stores.health, tiny), ", kept ", tiny.len);

    // despawn_where removes every entity whose component satisfies a named predicate.
    print("exhausted removed: ", emden::despawn_where(world, world.stores.health, exhausted));
    print("entities: ", emden::entity_count(world), ", markers: ", emden::count(world.stores.marker));

    // despawn_many skips handles that are already stale.
    print("despawn_many: ", emden::despawn_many(world, snapshot[..]));
    // despawn_all clears every entity that has the component.
    print("despawn_all: ", emden::despawn_all(world, world.stores.health));
    print("entities: ", emden::entity_count(world));
}
