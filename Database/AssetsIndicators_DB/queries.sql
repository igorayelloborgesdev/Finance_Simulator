USE AssetsIndicators;
-- select * from  dbo.IBOV_Historico
-- select * from dbo.[SetorEconomico]
-- select * from dbo.Subsetor
-- select * from dbo.Segmento

select * from dbo.Empresa as empresa

select 
    empresa.Nome,
    empresa.Codigo,
    segmento.Descritivo as segmentoDescritivo,
    segmentoClassificacao.Descritivo as segmentoClassificacaoDescritivo,
    setorEconomico.Descritivo as setorEconomicoDescritivo,
    subsetor.Descritivo as subsetor
from dbo.Empresa as empresa
LEFT JOIN dbo.Segmento as segmento
on empresa.SegmentoID = segmento.ID
LEFT JOIN dbo.SegmentoClassificacao as segmentoClassificacao
on empresa.SegmentoClassificacaoID = segmentoClassificacao.ID
LEFT JOIN dbo.[SetorEconomico] as setorEconomico
on empresa.SetorEconomicoID = setorEconomico.ID
LEFT JOIN dbo.[Subsetor] as subsetor
on empresa.SubsetorID = subsetor.ID
