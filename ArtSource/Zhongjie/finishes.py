"""CC0 maps. Both DCC and UE consume this slot schedule."""
def schedule():
    kit='modular_urban_apartments_facade'
    books='book_encyclopedia_set_01'
    for name,src,sub,tint,rate,dirt in [
        ('Joinery',kit,'objects_',(.78,1.08,1.02),1,0),
        ('Fascia',kit,'trim_01_',(1,1,1),1,0),
        ('Cornice',kit,'trim_02_',(1.14,1.24,1.21),1,0),
        ('Folio',books,'cover_',(1,1,1),1,0),
        ('Paper',books,'paper_',(1,1,1),1,0),
        ('Walnut','wooden_bookshelf_worn','',(.81,.7,.62),1,0),
        ('Sconce','industrial_wall_sconce','',(1,1,1),1,0),
        ('Earthen','planter_pot_clay','',(1,1,1),1,0),
        ('Limestone','grey_plaster_02','',(.85,.84,.783),.73,.25),
        ('Stucco','grey_plaster_02','',(.72,.718,.67),.79,.5),
        ('AgedBrick','worn_brick_wall','',(.57,.499,.408),.5,.93),
        ('Paving','concrete_pavement_03','',(1.39,1.43,1.47),1/2.1,0),
        ('WalnutRail','wood_table','',(.255,.102,.054),.81,.13)]:
        maps={k:src+'_'+sub+('diff' if sub and k=='Diffuse' else k) for k in ('Diffuse','arm','nor_dx')}
        yield name,maps,tint,rate,dirt
