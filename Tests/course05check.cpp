#include "M4Dynamics.h"
#include "TrackMath.h"
#include <cassert>
#include <cstdio>
#include <iterator>

struct Route {
    const char* name;
    int meters;
    std::span<const double[4]> bends;
    std::span<const double> landmarks;
};

constexpr Route routes[] = {
    {"Beijing", 16000, Beijing, BeijingSites},
    {"Sanya", 12000, Coast, CoastSites},
    {"Miaofeng", 9600, Pass, PassSites},
    {"Shenyang", 10500, Shenyang, ShenyangSites},
};

void geometry(const FRushTrack& track, const Route& route) {
    assert(track.Length() == route.meters && track.Half() > 2.2);
    assert(track.Practice() > 0 && track.Practice() < track.Length());
    assert(!route.landmarks.empty() && !route.bends.empty());
    double previous = -1;
    for (double station : route.landmarks) {
        assert(station >= 0 && station <= track.Length() && station > previous);
        previous = station;
    }

    previous = 0;
    double maxTurn = 0, lastHairpin = -1, minSeparation = track.Length();
    int hairpins = 0;
    for (const auto& [start, end, ramp, turn] : route.bends) {
        assert(start >= previous && end <= track.Length());
        assert(ramp > 0 && ramp * 2 < end - start);
        previous = end;
        if (std::abs(turn) >= 120) {
            if (hairpins) minSeparation = std::min(minSeparation, start - lastHairpin);
            lastHairpin = end;
            ++hairpins;
        }
        const double angle = (track.Heading(end) - track.Heading(start)) * 360 / UE_TWO_PI;
        assert(std::abs(angle - turn) < .001);
        maxTurn = std::max(maxTurn, std::abs(angle));
        for (double s : {start, start + ramp, end - ramp, end}) {
            assert(std::abs(track.Curve(s + 1e-5) - track.Curve(s - 1e-5)) < 1e-8);
        }
    }

    std::vector<FVector> center;
    center.reserve(route.meters + 1);
    double peakCurvature = 0, minGrade = 1, maxGrade = -1, closestSquared = 1e30;
    for (int s = 0; s <= route.meters; ++s) {
        const auto pos = track.At(s);
        assert(std::isfinite(pos.X + pos.Y + pos.Z));
        center.push_back(pos);
        const double grade = track.Grade(s);
        minGrade = std::min(minGrade, grade);
        maxGrade = std::max(maxGrade, grade);
        const double gradient = (track.Elevation(s + .01) - track.Elevation(s - .01)) / .02;
        assert(std::abs(gradient - grade) < 1e-8);
        peakCurvature = std::max(peakCurvature, std::abs(track.Curve(s)));
        // Compare the horizontal distance between non-adjacent road sections.
        // At() returns centimetres. Samples are one metre apart along the track.
        for (int j = 0; j <= s - 300; ++j) {
            const double dx = center[j].X - pos.X, dy = center[j].Y - pos.Y;
            closestSquared = std::min(closestSquared, dx*dx + dy*dy);
        }
    }
    const double nearest = std::sqrt(closestSquared) * .01;
    assert(nearest > 2 * track.Half() && peakCurvature > 0);
    std::printf("%s: %d m, %zu turns, %zu landmarks; sharpest %.1f deg, min radius %.1f m\n",
                route.name, route.meters, route.bends.size(), route.landmarks.size(),
                maxTurn, 1 / peakCurvature);
    std::printf("  grades %.2f%% to %.2f%%, rise %.1f m, min spacing at >=300 m %.2f m\n",
                100 * minGrade, 100 * maxGrade, track.Elevation(route.meters)-track.Elevation(0),
                nearest);
    if (hairpins) std::printf("  %d hairpins, min hairpin gap %.1f m\n", hairpins, minSeparation);
}

// Simulate a keyboard driver with a fixed reaction interval. This uses the
// actual car and track code, plus the road-frame integration from RushDrive.
bool drive(const FRushTrack& track, int suspension, int interval, bool slowForBends) {
    constexpr double step = 1. / 120.;
    FM4Dynamics car;
    car.suspension = suspension;
    double s = 0, side = -2.12, seconds = 0, peak = 0, minMargin = 1e6;
    int turn = 0;
    bool gas = true, brake = false;
    for (int frame = 0; s < track.Length() && frame < 60000; ++frame) {
        const double heading = track.Heading(s), curve = track.Curve(s);
        const double radius = std::clamp(1 - curve * side, .75, 1.25);
        if (frame % interval == 0) {
            const double error = car.speed * .27 * track.Curve(s + .31 * car.speed)
                - std::atan2(side, std::max(15., car.speed * .55)) - (car.heading - heading)
                - .14 * car.spin;
            turn = std::abs(error) <= .012 ? 0 : error > 0 ? 1 : -1;
            if (slowForBends) {
                double upcoming = .001;
                for (double d = 0; d <= car.speed*2.5; d += 10)
                    upcoming = std::max(upcoming, std::abs(track.Curve(s + d)));
                const double target = std::sqrt(22. / upcoming);
                gas = car.speed <= target;
                brake = car.speed > target + 3;
            }
        }
        car.Step(step, turn, gas, brake, false, false, heading, curve / radius,
                 std::atan(track.Grade(s) / radius));
        side += car.speed * std::sin(car.heading - heading) * step;
        s += car.speed * std::cos(car.heading - heading) * step / radius;
        const double border = track.Half() - 1.1 - 1.03 * std::abs(std::sin(car.yaw - heading));
        const double margin = border - std::abs(side);
        assert(std::isfinite(margin + s));
        minMargin = std::min(minMargin, margin);
        seconds += step;
        peak = std::max(peak, car.speed * 3.6);
        if (margin <= 0) break;
    }
    const bool passed = s >= track.Length() && minMargin > 0;
    std::printf("  %s %3d ms suspension %d %s at %.1f m, %.2f s, peak %.1f km/h, margin %.2f m\n",
                passed ? "PASS" : "FAIL", int(interval * 1000 / 120), suspension,
                slowForBends ? "braking" : "full gas", s, seconds, peak, minMargin);
    return passed;
}

int main() {
    FRushTrack track;
    int failures = 0;
    for (int id = 0; id < int(std::size(routes)); ++id) {
        track.Select(id);
        assert(track.Id == id);
        geometry(track, routes[id]);
        for (int suspension = 0; suspension < 3; ++suspension) {
            failures += !drive(track, suspension, 18, false);
            if (id == 2) {
                failures += !drive(track, suspension, 18, true);
                failures += !drive(track, suspension, 12, false);
            }
        }
    }
    return failures == 0 ? 0 : 1;
}
