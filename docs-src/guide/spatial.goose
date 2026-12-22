import emden from "nicodes/emden@v0.3.0";

struct Position { x: i32, y: i32 }
struct Schema { position: emden::Store<Position> }
struct Unit { position: Position }

fn count_near(world: const emden::World<Schema>&, index: const emden::Spatial&, x: i32, y: i32, radius: i32) -> i64 {
    var cursor = emden::spatial_near(index, x, y, radius);
    var found = 0;
    while emden::spatial_next(world, index, cursor).status == emden::Status.Ok { found++; }
    return found;
}

fn main() {
    var world = emden::world<Schema>(1, 16) { Schema { emden::store<Position>(16, 16) } };
    // Positions 0..64 by 0..64 in 8-wide cells, room for 16 index entries. Units are integer points.
    var index = emden::spatial(64, 64, 8, 16);

    var units: emden::Entity[..] = [..8];
    for i: i32 in 8 {
        let at = Position { i * 8, i * 8 % 24 };
        let unit = emden::spawn(world, Unit { at }).entity;
        units.push(unit);
        emden::spatial_insert(index, unit, at.x, at.y);
    }
    print("indexed: ", emden::spatial_count(index), " of ", emden::spatial_capacity(index));
    print("within 12 of (24, 0): ", count_near(world, index, 24, 0, 12));

    // A rectangle is inclusive on every side.
    var area = emden::spatial_area(index, 16, 0, 32, 16);
    while true {
        let hit = emden::spatial_next(world, index, area);
        if hit.status != emden::Status.Ok { break; }
        print("in rectangle: slot ", hit.entity.slot, " at ", hit.x, ",", hit.y);
    }

    // Lookup at a point, and a walk that survives despawns.
    print("at (16, 16): ", emden::spatial_at(world, index, 16, 16).status);
    print("at (17, 16): ", emden::spatial_at(world, index, 17, 16).status);
    emden::despawn(world, units[3]);
    print("after a despawn: ", count_near(world, index, 24, 0, 12));

    // Rebuild each frame: clear, then insert. Clearing invalidates walks in progress.
    var stale = emden::spatial_near(index, 0, 0, 5);
    emden::spatial_clear(index);
    print("stale walk: ", emden::spatial_next(world, index, stale).status);
}
