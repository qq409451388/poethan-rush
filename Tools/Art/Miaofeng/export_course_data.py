"""Compile the repository's actual no-engine track arithmetic into CSV.
No extra track data or invented physics. Sanya and Miaofeng supported.
"""
from pathlib import Path
import argparse, subprocess, tempfile, sys, os, shutil
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--project',type=Path,required=True)
p.add_argument('--course',choices=('miaofeng','sanya'),default='miaofeng')
p.add_argument('--output',type=Path,required=True)
a=p.parse_args()
project=a.project.resolve()
sys.path.insert(0,str(project/'Tests'))
from run import extract_track
compiler=shutil.which(os.getenv('CXX','g++'))
if not compiler:raise RuntimeError('Set CXX to a C++20 compiler (g++ / clang++)')
with tempfile.TemporaryDirectory() as tmp:
    temp=Path(tmp);extract_track(project/'Source/Rush',temp)
    idname='Miaofeng' if a.course=='miaofeng' else 'Sanya'
    code='''#include "TrackMath.h"
#include <cstdio>
int main(){
  FRushTrack t;t.Select(RushCourses::'''+idname+''');
  std::puts("station_m,x_m,y_m,z_m,heading_rad,curvature_1_per_m,grade");
  for(int s=0;s<=t.Length();++s){
    auto p=t.At(s);
    std::printf("%d,%.9f,%.9f,%.9f,%.10f,%.10f,%.10f\\n",s,p.X*.01,p.Y*.01,p.Z*.01,t.Heading(s),t.Curve(s),t.Grade(s));
  }
}'''
    file=temp/'export.cpp';file.write_text(code)
    exe=temp/'export'
    subprocess.run([compiler,'-std=c++20','-O2','-I',str(project/'Source/Rush'),'-I',str(project/'Tests'),'-I',tmp,str(file),'-o',str(exe)],check=True)
    a.output.parent.mkdir(parents=True,exist_ok=True)
    with a.output.open('wb') as dest:subprocess.run([str(exe)],stdout=dest,check=True)
