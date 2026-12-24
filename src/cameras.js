// Repeatable cameras. pos and target are [Easting, Northing, NAVD88 height] in EPSG:26918 metres; sun is [azimuth, altitude] degrees.
export const CAMERAS=[
 {id:'regional',label:'The whole valley',pos:[447500,4478500,8200],target:[469500,4500500,60],fov:38,sun:[250,33],fog:.00003,spp:128},
 {id:'three_cities',label:'Three cities',pos:[452500,4488000,2600],target:[467500,4497500,60],fov:38,sun:[230,30],spp:128},
 {id:'allentown',label:'Allentown',pos:[457700,4492300,1150],target:[460050,4494800,90],fov:36,sun:[225,36]},
 {id:'bethlehem',label:'Bethlehem',pos:[466300,4494200,900],target:[468300,4496100,70],fov:38,sun:[225,34]},
 {id:'easton',label:'Easton and the forks',pos:[484600,4502200,1100],target:[482300,4504200,50],fov:40,sun:[210,34]},
 {id:'district',label:'Downtown Allentown',pos:[459640,4494130,330],target:[460030,4494740,110],fov:36,sun:[146,36]},
 {id:'hamilton_west',label:'Hamilton Street, walking west',pos:[460056.8,4494706.4,112.96],target:[459780,4494611,124],fov:58,sun:[205,42],shadowR:190},
 {id:'hamilton_east',label:'Hamilton Street to Center Square',pos:[460020.4,4494689.5,113.27],target:[460096,4494709,118.5],fov:52,sun:[205,42],shadowR:190},
 {id:'center_square',label:'Center Square and the arena',pos:[460120,4494682,112.34],target:[460066,4494724,125.5],fov:60,sun:[205,42],shadowR:190},
 {id:'eighth_street',label:'800 block toward the PPL Building',pos:[459898.7,4494649.7,114.56],target:[459752,4494623,139],fov:64,sun:[205,42],shadowR:190},
 {id:'crossing',label:'Crossing Hamilton at Center Square',pos:[460084.4,4494688.8,112.57],target:[460070,4494721,114.2],fov:62,sun:[205,42],shadowR:190},
 {id:'eighth_bridge',label:'Eighth Street Bridge',pos:[460420,4493760,175],target:[460090,4494060,88],fov:46,sun:[150,40]},
 {id:'bridge_arches',label:'Eighth Street Bridge arches',pos:[460085,4493905,116],target:[460160,4494010,92],fov:60,sun:[232,36]},
 {id:'riverbank',label:'Lehigh River at Bethlehem',pos:[467560,4495930,118],target:[467990,4496075,72],fov:46,sun:[215,36]},
 {id:'evening',label:'Evening over Allentown',pos:[459420,4493830,235],target:[460060,4494730,98],fov:33,sun:[258,19],spp:160},
 {id:'topdown',label:'Straight down',qa:1,pos:[460043,4494786,1200],target:[460043,4494786.5,100],fov:30,sun:[200,50]}
];
