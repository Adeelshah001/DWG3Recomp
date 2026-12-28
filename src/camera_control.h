#pragma once
#include <algorithm>
#include <atomic>
#include <cmath>
#include <istream>
#include <string>
namespace dwg2::camera {
inline std::atomic<int> percent{0};
constexpr bool ValidPercent(int value) { return value>=0&&value<=100&&value%5==0; }
// Always scale the original perspective angle, never a previously scaled value.
inline double AdjustedAngle(double radians,int value) {
 constexpr double pi=3.14159265358979323846;
 if(!ValidPercent(value)||!value)return radians;
 const double factor=1.0+value/100.0;
 return std::isfinite(radians)&&radians>0&&radians<pi/factor?radians*factor:radians;
}
// Preserve near * tan(fov / 2) vertical half-height when widening FOV to avoid ground clipping.
inline float AdjustedNear(float orig_near,double orig_fov,double adj_fov) {
 constexpr double pi=3.14159265358979323846;
 if(!(std::isfinite(orig_near)&&orig_near>0.0f&&std::isfinite(orig_fov)&&std::isfinite(adj_fov)&&
      orig_fov>0.0&&adj_fov>orig_fov&&adj_fov<pi)) {
  return orig_near;
 }
 const float scaled=static_cast<float>(double(orig_near)*std::tan(0.5*orig_fov)/std::tan(0.5*adj_fov));
 return std::min(orig_near,std::max(1.0f,scaled));
}
inline double ExtendedAngle(double radians) { return AdjustedAngle(radians,10); }
inline bool ReadPreference(std::istream& input,int& value) {
 std::string token;int candidate;
 if(!(input>>token))return false;
 if(token=="DWG2_FOV_V2") {if(!(input>>candidate)||!ValidPercent(candidate))return false;}
 else if(token=="0")candidate=0;
 else if(token=="1")candidate=10; // Preserve the previous Default/Extended setting.
 else return false;
 std::string extra;if(input>>extra)return false;
 value=candidate;return true;
}
}
