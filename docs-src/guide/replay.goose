import emden from "nicodes/emden@v0.3.0";
import os;

struct Score { points: i32 }
struct Schema { score: emden::Store<Score> }
struct Player { score: Score }

enum Input { Join, Leave { index: i64 }, Gain { index: i64, points: i32 } }

// Run a recorded input list against a fresh world and return a canonical text view.
fn run(owner: u64, inputs: const Input[:]) -> u8[>..] {
    var world = emden::world<Schema>(owner, 8) { Schema { emden::store<Score>(8, 8) } };
    var players: emden::Entity[..] = [..8];
    for input in inputs {
        match input {
            Join => { players.push(emden::spawn(world, Player { Score { 0 } }).entity); },
            Leave leave => { emden::despawn(world, players[leave.index]); },
            Gain gain => {
                var score = Score { 0 };
                if emden::read(world, world.stores.score, players[gain.index], score) == emden::Status.Ok {
                    emden::replace(world, world.stores.score, players[gain.index], Score { score.points + gain.points });
                }
            },
        }
    }
    var view: u8[>..] = [];
    var cursor = emden::query(world, world.stores.score);
    while true {
        let row = emden::next(world, cursor, world.stores.score);
        if row.status != emden::Status.Ok { break; }
        var score = Score { 0 };
        emden::read(world, world.stores.score, row.entity, score);
        format(view, "slot ", row.entity.slot, " gen ", row.entity.generation, " points ", score.points, "\n");
    }
    return view;
}

fn main() {
    let inputs: Input[6] = [
        Input.Join, Input.Join, Input.Gain { 0, 5 }, Input.Leave { 0 }, Input.Join, Input.Gain { 2, 7 },
    ];
    let first = run(1, inputs[..]);
    let second = run(2, inputs[..]);
    write_stdout(first);
    print("identical across runs and owner IDs: ", first == second);
}
