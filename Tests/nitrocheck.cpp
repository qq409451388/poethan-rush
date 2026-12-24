#include "M4Dynamics.h"
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <initializer_list>

using Car = FM4Dynamics;
constexpr double dt = 1.0 / 120;
constexpr int cycle = 300;
static_assert(Car::NitroCapacity == 3 && Car::NitroDuration == 2.5);

// Report the failing input state without invoking an interactive assertion dialog.
void check(bool ok, const Car& c, const char* message) {
    if (ok) return;
    std::fprintf(stderr, "%s: fuel %.12f earned %.12f timer %.12f chain %d speed %.2f\n",
                 message, c.fuel, c.nitroEarned, c.nitro, c.nitroChain, c.speed * 3.6);
    std::exit(1);
}

bool near(double a, double b) { return std::abs(a - b) < 1e-9; }

void tick(Car& c, bool boost = false, int drift = 0, bool brake = false) {
    c.Step(dt, drift, !brake, brake, drift != 0, boost, 0, 0, 0);
    check(c.fuel >= 0 && c.fuel <= 3, c, "capacity");
    check(c.NitroCharges() == int(c.fuel) && near(c.NitroFraction(), c.fuel - int(c.fuel)),
          c, "whole and fractional charges");
    check(c.nitro >= 0 && c.nitro <= Car::NitroDuration, c, "timer range");
    check(c.nitroEarned >= 0 && c.nitroEarned <= c.fuel + 1e-9, c, "earned range");
    check(c.nitro > 0 ? c.nitroChain >= 1 : c.nitroChain == 0 && c.nitroEarned == 0,
          c, "chain state");
}

Car ready(double fuel, int setup = 1) {
    Car c;
    c.speed = 290 / 3.6;
    c.suspension = setup;
    c.fuel = fuel;
    return c;
}

void manual() {
    for (double stock : {0., .55, .999, 1., 1.25, 2., 2.87, 3.}) {
        Car c = ready(stock);
        tick(c, true);
        const bool fires = stock >= 1;
        const double left = stock - int(fires);
        check(near(c.fuel, left) && c.nitroChain == int(fires)
              && c.nitro == (fires ? Car::NitroDuration : 0), c, "first press");
        for (int i = 1; i <= 2 * cycle; ++i) {
            tick(c, true);
            check(near(c.fuel, left) && near(c.nitro, fires && i < cycle ?
                  (cycle - i) * dt : 0) && c.nitroEarned == 0, c, "held press or duration");
        }
        tick(c);
        tick(c, true);
        check(near(c.fuel, left - int(left >= 1)) && (c.nitro > 0) == (left >= 1),
              c, "fresh press after release");
    }
    Car c = ready(3);
    tick(c, true);
    for (int i = 1; i <= cycle + 30; ++i) {
        // Tap mid-cycle, release, then hold a second press through expiry.
        tick(c, i == 33 || i >= cycle - 5);
        check(c.fuel == 2 && (c.nitro > 0) == (i < cycle), c, "queued press");
    }
    c = ready(2);
    tick(c, true, 0, true);
    tick(c, true);
    check(c.fuel == 2 && c.nitro == 0, c, "braking cannot queue a press");
    std::puts("PASS one charge per press, no repeat, no queue, 300 ticks per cycle");
}

void partial(int turn) {
    Car c = ready(2.75);
    tick(c, true);
    for (int i = 0; i < 100; ++i) tick(c, false, turn);
    tick(c, false, 0, true);
    const double saved = c.fuel;
    check(saved > 2 && saved < 2.75 && near(c.nitroEarned, saved - 1.75),
          c, "partial drift gain");
    for (int i = 0; i < cycle; ++i) tick(c);
    check(c.nitro == 0 && near(c.fuel, saved), c, "partial gain survived expiry");
    tick(c, true);
    check(near(c.fuel, saved - 1) && c.nitroChain == 1 && c.nitroEarned == 0,
          c, "new chain ignores previously earned fraction");
}

void rounding() {
    // Inject the equivalent of a completed drift to isolate the expiry boundary.
    for (double earned : {.99999, 1. - 1e-13, 1., 1. + 1e-13, 1.25}) {
        Car c = ready(1.25);
        tick(c, true);
        c.fuel += earned;
        c.nitroEarned = earned;
        for (int i = 0; i < cycle; ++i) tick(c);
        if (near(earned, 1.) || earned > 1.) {
            check(c.nitroChain == 2 && near(c.nitro, Car::NitroDuration)
                  && near(c.nitroEarned, earned - 1) && near(c.fuel, .25 + earned - 1),
                  c, "roundoff blocked renewal or dropped the excess");
        } else {
            check(c.nitro == 0 && near(c.fuel, .25 + earned), c, "shortfall spent the reserve");
        }
    }
    std::puts("PASS renewal threshold and floating-point tolerance");
}

void continuous(int setup, int turn, double stock) {
    Car c = ready(stock, setup);
    tick(c, true);
    const double reserve = stock - 1;
    // Ten renewals outlast both a full magazine and a short chain counter.
    for (int i = 1; i <= 10 * cycle; ++i) {
        tick(c, false, turn);
        check(c.drift && c.nitro > 0 && c.nitroChain == 1 + i / cycle,
              c, "interrupted continuous drift");
        check(near(c.nitro, (cycle - i % cycle) * dt), c, "renewal timing");
        check(near(c.fuel - c.nitroEarned, reserve), c, "reserve or overflow lost");
        if (i == cycle && stock == 1) {
            check(c.nitroEarned > 0 && c.nitroEarned < 1, c, "fraction carried forward");
        }
        if (stock == 3 && i % cycle == cycle - 1) {
            check(c.fuel == 3 && c.NitroFraction() == 0 && near(c.nitroEarned, 1),
                  c, "drift beyond capacity");
        }
    }
    tick(c, false, 0, true);
    const double total = c.fuel;
    const int pending = int(c.nitroEarned + 1e-9);
    for (int i = 1; i <= (pending + 1) * cycle; ++i) tick(c);
    check(c.nitro == 0 && near(c.fuel, total - pending) && c.fuel + 1e-9 >= reserve,
          c, "coasting consumed the reserve");
}

int main() {
    manual();
    rounding();
    for (int turn : {-1, 1}) {
        partial(turn);
        Car c = ready(.99);
        for (int i = 0; i < 4 * cycle; ++i) tick(c, true, turn);
        check(c.fuel == 3 && c.nitro == 0, c, "held empty press fired after filling");
        for (int setup = 0; setup < 3; ++setup)
            for (double stock : {1., 2.25, 3.}) continuous(setup, turn, stock);
    }
    std::puts("PASS partial gain, capacity, 18 continuous drift runs x 10 renewals, reserve retained");
}
