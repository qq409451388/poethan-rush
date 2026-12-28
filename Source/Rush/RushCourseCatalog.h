#pragma once

// Stable IDs deliberately preserve the old track IDs for historical receipts
// and legacy diagnostic captures. Menu rows are a separate ordered catalog.
namespace RushCourses
{
    constexpr int ChangAnLegacy=0, Sanya=1, Miaofeng=2, ZhongjieLegacy=3, Training=4, Zhongguancun=5;
    constexpr int InternalCount=6;
    constexpr int ZhongguancunLength=8600;
    constexpr int Selectable[]={Zhongguancun,Miaofeng,Sanya,Training};
    constexpr int SelectableCount=int(sizeof(Selectable)/sizeof(Selectable[0]));

    constexpr int IdAtRow(int Row)
    {
        return Row>=0&&Row<SelectableCount?Selectable[Row]:-1;
    }
    constexpr int RowOf(int Id)
    {
        for(int I=0;I<SelectableCount;++I)if(Selectable[I]==Id)return I;
        return -1;
    }
    constexpr bool IsSelectable(int Id){return RowOf(Id)>=0;}
    constexpr bool IsPreview(int Id){return Id==Zhongguancun;}
    // Missing/retired current IDs return the first selectable row.
    constexpr int Cycle(int Id,int Step)
    {
        const int Row=RowOf(Id);
        if(Row<0)return IdAtRow(0);
        return IdAtRow((Row+(Step%SelectableCount)+SelectableCount)%SelectableCount);
    }
}
