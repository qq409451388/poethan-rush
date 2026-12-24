#pragma once

// Small standard-library stand-ins for the types used by the track arithmetic.
// No editor, engine headers, graphics device, or game assets are required.
#include <algorithm>
#include <cmath>
#include <cstddef>
#include <numbers>
#include <span>
#include <vector>

using int32 = int;
constexpr double UE_TWO_PI = 2.0 * std::numbers::pi;

struct FVector2D {
    double X, Y;
    FVector2D(double x, double y) : X(x), Y(y) {}
    static const FVector2D ZeroVector;
    FVector2D operator+(const FVector2D& v) const { return {X + v.X, Y + v.Y}; }
};
inline const FVector2D FVector2D::ZeroVector{0, 0};

struct FVector {
    double X, Y, Z;
    FVector(double x, double y, double z) : X(x), Y(y), Z(z) {}
};

template<class T>
struct TArray : std::vector<T> {
    void Add(const T& value) { this->push_back(value); }
    void Reset() { this->clear(); }
    T Last() const { return this->back(); }
    int Num() const { return int(this->size()); }
};

template<std::size_t N>
std::span<const double[4]> MakeArrayView(const double (&a)[N][4]) { return a; }

namespace FMath {
inline double DegreesToRadians(double d) { return d * UE_TWO_PI / 360.; }
inline double Sin(double x) { return std::sin(x); }
inline double Cos(double x) { return std::cos(x); }
template<typename T> T Clamp(T x, T a, T b) { return std::clamp(x,a,b); }
template<typename T> T Min(T a, T b) { return std::min(a,b); }
inline double Lerp(double a, double b, double t) { return a + (b - a) * t; }
inline FVector2D Lerp(FVector2D a, FVector2D b, double t) {
    return {Lerp(a.X, b.X, t), Lerp(a.Y, b.Y, t)};
}
}

#include <course05check.generated.h>
