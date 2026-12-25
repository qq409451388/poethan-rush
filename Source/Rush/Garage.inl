    void Garage(const ARushMode& Mode)
    {
        using UI=FRushMenu;
        const auto& M=Mode.Menu;
        const auto& V=M.Draft;
        const auto& P=V.Tune();
        const float L=W*.5f-590,Y=H*.5f-364;
        Bar(0,0,W,H,Fade(Navy,.6f));
        Bar(L,Y,1180,728,Fade(Navy,.97f),10);
        Bar(L,Y,156,6,Lime);
        Label(TEXT("车库调校"),L+44,Y+56,40,White);
        Label(TEXT("M4  /  COMPETITION"),L+109,Y+104,17,Cyan,true,TEXT("BlackItalic"));
        Label(TEXT("点击左侧项目切换预设"),L+355,Y+91,20,Blue);
        const TCHAR* TuneNames[]={TEXT("赛道抓地"),TEXT("运动小漂"),TEXT("均衡运动"),TEXT("街头漂移"),TEXT("专业漂移")};
        const TCHAR* DriveNames[]={TEXT("前驱"),TEXT("后驱"),TEXT("四驱 40 / 60"),TEXT("四驱 58 / 42")};
        const TCHAR* AidNames[]={TEXT("普通"),TEXT("运动"),TEXT("专家")};
        const TCHAR* SpringNames[]={TEXT("舒适"),TEXT("运动"),TEXT("赛道")};
        const TCHAR* Names[]={TEXT("调校方向"),TEXT("驱动形式"),TEXT("驾驶辅助"),TEXT("悬挂"),TEXT("氮气瓶"),TEXT("ABS"),TEXT("幽灵车")};
        const TCHAR* Values[]={TuneNames[V.tune],DriveNames[V.drive],AidNames[V.aid],SpringNames[V.suspension],
            V.large?TEXT("大瓶 · 按住 C"):TEXT("三格 · 点按 C"),V.absOn?TEXT("开启"):TEXT("关闭"),M.DraftGhost?TEXT("开启"):TEXT("关闭")};
        for(int I=0;I<7;++I){
            const auto Box=UI::Bounds(UI::Tune+I,W,H);
            const float Row=Box.GetCenter().Y;
            const bool Hot=M.Hover==UI::Tune+I;
            Bar(Box.Min.X,Box.Min.Y,524,58,Hot?Lime:Fade(Blue,.13f),5);
            Label(Names[I],L+61,Row,21,Hot?Navy:Blue);
            Label(Values[I],L+355,Row,23,Hot?Navy:White,true);
            Label(TEXT("›"),L+532,Row,32,Hot?Navy:Cyan,true);
        }
        const float A=L+625;
        Label(TEXT("车辆状态"),A,Y+62,28,White);
        Label(FString::Printf(TEXT("前轴配重   %.0f%%"),V.FrontLoad()*100),A+305,Y+62,21,Cyan);
        const TCHAR* Axes[]={TEXT("转向响应"),TEXT("悬挂硬度"),TEXT("车尾稳定"),TEXT("前刹车比"),TEXT("轮胎抓地"),
            TEXT("差速锁止"),TEXT("漂移角度"),TEXT("集气效率")};
        const double Levels[]={P.rack/1.2,(V.suspension+1)/3.,P.stability,P.brakeFront,
            P.grip/1.15,P.differential,P.angle/1.18,P.charge/1.5};
        for(int I=0;I<8;++I){
            const float Row=Y+144+I*52;
            Label(Axes[I],A,Row,20,Blue);
            Bar(A+125,Row-4,307,8,Fade(Blue,.24f),3);
            Bar(A+125,Row-4,307*Levels[I],8,I<4?Cyan:Lime,3);
            Label(FString::FromInt(FMath::RoundToInt32(Levels[I]*100)),A+477,Row,19,White,true);
        }
        Label(M.WriteError?TEXT("保存失败，请检查 Saved 目录权限"):V.aid==2?
              TEXT("专家模式关闭反打、牵引和稳定辅助"):TEXT("不同调校独立记录个人最佳"),A,Y+565,21,M.WriteError?Amber:Blue);
        MenuButton(Mode,UI::Back,TEXT("取消"));
        MenuButton(Mode,UI::Apply,TEXT("应用调校"),true);
    }
