import emden from "nicodes/emden@v0.3.0";

struct Position { x: i32, y: i32 }
struct Health { points: i32 }
struct Schema {
    position: emden::Store<Position>,
    health:   emden::Store<Health>,
    frozen:   emden::Store<bool>,   // a tag: presence is the data
}
struct Unit { position: Position, health: Health }   // field names match Schema columns
struct Stray { speed: i32 }                          // no "speed" column exists

fn main() {
    var world = emden::world<Schema>(1, 8) {
        Schema { emden::store<Position>(8, 8), emden::store<Health>(8, 8), emden::store<bool>(8, 2) }
    };

    // A bundle spawns an entity with several components in one checked step.
    let unit = emden::spawn(world, Unit { Position { 3, 4 }, Health { 10 } });
    print("spawn: ", unit.status);
    let entity = unit.entity;

    // read copies a value into a variable you own.
    var position = Position { 0, 0 };
    assert(emden::read(world, world.stores.position, entity, position) == emden::Status.Ok);
    print("position: ", position.x, ",", position.y);

    // replace needs the component to exist; insert needs it to be missing.
    print("replace: ", emden::replace(world, world.stores.position, entity, Position { 5, 6 }));
    print("insert again: ", emden::insert(world, world.stores.position, entity, Position { 0, 0 }));
    print("has frozen: ", emden::has(world, world.stores.frozen, entity));
    print("insert frozen: ", emden::insert(world, world.stores.frozen, entity, true));
    print("has frozen: ", emden::has(world, world.stores.frozen, entity));
    print("remove frozen: ", emden::remove(world, world.stores.frozen, entity));
    print("remove frozen again: ", emden::remove(world, world.stores.frozen, entity));

    // A bundle field that matches no store is rejected before anything changes.
    print("stray bundle: ", emden::spawn(world, Stray { 1 }).status, ", entities: ", emden::entity_count(world));

    // The frozen store was built with room for 2 rows, so a third tag reports Capacity.
    let second = emden::spawn(world).entity;
    let third = emden::spawn(world).entity;
    print("tag 1: ", emden::insert(world, world.stores.frozen, entity, true));
    print("tag 2: ", emden::insert(world, world.stores.frozen, second, true));
    print("tag 3: ", emden::insert(world, world.stores.frozen, third, true));
    print("frozen rows: ", emden::count(world.stores.frozen));
}
