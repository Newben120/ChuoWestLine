// Where a person can stand and sit in a saloon, worked out from data/interior.json. All numbers in the frame of the car.

const SEAT_FRONT = 0.83;                // front edge of the long seats, distance from the car axis
const WALL = 1.36;
const PASSAGE = 0.36;                   // free half width in the passage to the next car
const PARTITION = [8.24, 8.28];         // wall between saloon and cab
const DRIVER_EYE = 1.57;                // of a driver on the seat, above the floor

/**
 * @param {object} interior contents of data/interior.json
 * @param {string} carId
 * @param {{doorCentres: number[], doorOpening: number}} side from data/dimensions.json
 * @returns {{floor: number, x: [number, number], z: [number, number], blocks: number[][], seats: Seat[], doors: {front?: number[], rear?: number[], cab?: number[]},
 *   exits: {door: 1 | 2 | 3, z: number}[], exitHalf: number,
 *   cab: null | {end: 1 | -1, z: number, doorX: number[], leaves: Record<string, number[]>}}}
 *   exits: the passenger doors, alike on both sides, and half their clear width; blocks: [x0, x1, z0, z1]; doors: what a shut door blocks, by end, and the door to the cab; cab.end: 1 = the cab is at the 中津川 end;
 *   cab.z: the partition; cab.leaves: what the leaves of the hinged doors block when they stand open
 * @typedef {{x: number, z: number, yaw: number, eye?: number, room?: 'cab', stand?: {x: number, z: number}}} Seat
 *   yaw: direction of view of somebody sitting there, 0 = -z, positive to the left; eye: above the floor; stand: where he gets up to
 */
export function saloonSpace(interior, carId, { doorCentres, doorOpening }) {
  const car = interior.cars[carId];
  const blocks = [];
  const seats = [];
  for (const s of car.seats) {
    const side = s.side === 'mountain' ? 1 : -1;
    const [z0, z1] = s.z;
    if (s.kind === 'cross') {
      blocks.push([...s.x, z0, z1]);
      const back = s.facing === 'rear' ? 1 : -1;            // facing 名古屋方 = -z
      for (const f of [0.25, 0.75]) seats.push({ x: s.x[0] + (s.x[1] - s.x[0]) * f, z: (z0 + z1) / 2 - 0.05 * back, yaw: back > 0 ? 0 : Math.PI });
      continue;
    }
    blocks.push(side > 0 ? [SEAT_FRONT, 1.45, z0 - 0.03, z1 + 0.03] : [-1.45, -SEAT_FRONT, z0 - 0.03, z1 + 0.03]);
    for (let i = 0; i < s.seats; i++) seats.push({ x: side * 1.10, z: z0 + ((i + 0.5) * (z1 - z0)) / s.seats, yaw: side * (Math.PI / 2) });
  }
  for (const i of car.items) {
    if (i.id === 'wheelchair') continue;
    const x = i.x ?? [1.2, 1.42];
    blocks.push([...(i.side === 'sea' ? [-x[1], -x[0]] : x), ...i.z]);
  }
  // End walls with a door in the middle; behind it the passage leads on to the coupling plane, 10 m from the middle of the car.
  const z = [...car.interior.z];
  const doors = {};
  for (const [i, end, out] of [[1, 'front', 1], [0, 'rear', -1]]) {
    if (Math.abs(z[i]) < 9) continue;                       // the wall of a cab
    const [a, b] = [z[i], out * 10.8].sort((p, q) => p - q);
    blocks.push([PASSAGE, 1.6, a, b], [-1.6, -PASSAGE, a, b]);
    doors[end] = [-PASSAGE, PASSAGE, ...[z[i] + out * 0.06, z[i] + out * 0.11].sort((p, q) => p - q)];
    z[i] = out * 10.8;
  }
  let cab = null;
  if (car.cab) {
    // Written in a frame whose cab points to +z; the other end is the same, turned round.
    const room = interior.cabRoom;
    const q = car.cab === 'front' ? 1 : -1;
    const turn = ([x0, x1, z0, z1]) => [Math.min(q * x0, q * x1), Math.max(q * x0, q * x1), Math.min(q * z0, q * z1), Math.max(q * z0, q * z1)];
    const [d0, d1] = interior.cabWall.doorX.value.map((v) => -v).reverse();
    const wall = room.frontWallZ.value;
    const { desk, assist, locker, seat, booth } = Object.fromEntries(['desk', 'assist', 'locker', 'seat', 'booth'].map((k) => [k, room[k].value]));
    blocks.push(...[
      [d1, 1.6, ...PARTITION], [-1.6, d0, ...PARTITION],
      [booth.door.x[0], booth.post.x[0], PARTITION[1], booth.door.panel - 0.05], [booth.door.x[0], booth.post.x[1], booth.post.z[0], wall],
      [desk.slant[0], 1.6, desk.front, wall], [desk.slant[1], 1.6, desk.front + 0.2, wall], [-1.6, -assist.x[0], assist.front, wall],
      [-locker.x[1], -locker.x[0], ...locker.z],
      [seat.x - 0.215, seat.x + 0.215, seat.z - 0.2, seat.z + 0.2],
    ].map(turn));
    doors.cab = turn([d0, d1, ...PARTITION]);
    seats.push({ x: q * seat.x, z: q * (seat.z + 0.04), yaw: q > 0 ? Math.PI : 0, eye: DRIVER_EYE, room: 'cab', stand: { x: q * 0.54, z: q * 8.98 } });
    const hinge = d0 - 0.01;
    cab = {
      end: q, z: q * PARTITION[1], doorX: turn([d0, d1, 0, 0]).slice(0, 2),
      leaves: { partition_door: turn([hinge - 0.03, hinge + 0.05, PARTITION[1], 8.95]), front_gangway_door: turn([-0.43, -0.32, 9.08, wall]) },
      shut: { driver_door: turn([...booth.door.x, booth.door.panel, booth.post.z[0]]) },
    };
    z[q > 0 ? 1 : 0] = q * wall;
  }
  const exits = [...doorCentres].sort((a, b) => b - a).map((at, i) => ({ door: i + 1, z: at }));       // number 1 is next to 中津川
  return { floor: interior.section.floorY.value, x: [-WALL, WALL], z, blocks, seats, doors, exits, exitHalf: doorOpening / 2 - 0.03, cab };
}
