module PaldeaIntegrated
  ROOT="Data/blue-paldea-integrated-qa/".freeze
  OWNERS={8005=>"west",8008=>"west",8009=>"west",8010=>"west",8011=>"west",8015=>"west",8016=>"west",8017=>"west",8019=>"west",8020=>"west",8021=>"west",8022=>"west",8023=>"west",8024=>"west",8025=>"west",8026=>"west",8030=>"west",8033=>"west",8036=>"west",8037=>"west",8038=>"west",8039=>"west",8040=>"west",8041=>"west",8042=>"west",8043=>"west",8044=>"west",8045=>"west",8050=>"west",8051=>"west",8052=>"west",8053=>"west",8054=>"west",8055=>"west",8056=>"west",8057=>"west",8059=>"west",8060=>"west",8061=>"west",8062=>"west",8067=>"west",8068=>"west",8070=>"west",8071=>"west",8079=>"west",8081=>"west",8082=>"west",8083=>"west",8084=>"west",8085=>"west",8086=>"west",8088=>"west",8089=>"west",8090=>"west",8000=>"native",8001=>"native",8002=>"native",8003=>"native",8004=>"native",8006=>"native",8007=>"native",8012=>"native",8013=>"native",8014=>"native",8018=>"native",8027=>"native",8028=>"native",8029=>"native",8031=>"native",8034=>"native",8058=>"native",8063=>"private",8064=>"private",8065=>"private",8066=>"private",8069=>"private",8073=>"private",8074=>"private",8075=>"private",8076=>"private",8078=>"private",8080=>"private"}.freeze
  PATHS={8005=>"Data/blue-paldea-campaign-android/Map8005.rxdata",8008=>"Data/blue-paldea-campaign-android/Map8008.rxdata",8009=>"Data/blue-paldea-campaign-android/Map8009.rxdata",8010=>"Data/blue-paldea-campaign-android/Map8010.rxdata",8011=>"Data/blue-paldea-campaign-android/Map8011.rxdata",8015=>"Data/blue-paldea-campaign-android/Map8015.rxdata",8016=>"Data/blue-paldea-campaign-android/Map8016.rxdata",8017=>"Data/blue-paldea-campaign-android/Map8017.rxdata",8019=>"Data/blue-paldea-campaign-android/Map8019.rxdata",8020=>"Data/blue-paldea-campaign-android/Map8020.rxdata",8021=>"Data/blue-paldea-campaign-android/Map8021.rxdata",8022=>"Data/blue-paldea-campaign-android/Map8022.rxdata",8023=>"Data/blue-paldea-campaign-android/Map8023.rxdata",8024=>"Data/blue-paldea-campaign-android/Map8024.rxdata",8025=>"Data/blue-paldea-campaign-android/Map8025.rxdata",8026=>"Data/blue-paldea-campaign-android/Map8026.rxdata",8030=>"Data/blue-paldea-campaign-android/Map8030.rxdata",8033=>"Data/blue-paldea-campaign-android/Map8033.rxdata",8036=>"Data/blue-paldea-campaign-android/Map8036.rxdata",8037=>"Data/blue-paldea-campaign-android/Map8037.rxdata",8038=>"Data/blue-paldea-campaign-android/Map8038.rxdata",8039=>"Data/blue-paldea-campaign-android/Map8039.rxdata",8040=>"Data/blue-paldea-campaign-android/Map8040.rxdata",8041=>"Data/blue-paldea-campaign-android/Map8041.rxdata",8042=>"Data/blue-paldea-campaign-android/Map8042.rxdata",8043=>"Data/blue-paldea-campaign-android/Map8043.rxdata",8044=>"Data/blue-paldea-campaign-android/Map8044.rxdata",8045=>"Data/blue-paldea-campaign-android/Map8045.rxdata",8050=>"Data/blue-paldea-campaign-android/Map8050.rxdata",8051=>"Data/blue-paldea-campaign-android/Map8051.rxdata",8052=>"Data/blue-paldea-campaign-android/Map8052.rxdata",8053=>"Data/blue-paldea-campaign-android/Map8053.rxdata",8054=>"Data/blue-paldea-campaign-android/Map8054.rxdata",8055=>"Data/blue-paldea-campaign-android/Map8055.rxdata",8056=>"Data/blue-paldea-campaign-android/Map8056.rxdata",8057=>"Data/blue-paldea-campaign-android/Map8057.rxdata",8059=>"Data/blue-paldea-campaign-android/Map8059.rxdata",8060=>"Data/blue-paldea-campaign-android/Map8060.rxdata",8061=>"Data/blue-paldea-campaign-android/Map8061.rxdata",8062=>"Data/blue-paldea-campaign-android/Map8062.rxdata",8067=>"Data/blue-paldea-campaign-android/Map8067.rxdata",8068=>"Data/blue-paldea-campaign-android/Map8068.rxdata",8070=>"Data/blue-paldea-campaign-android/Map8070.rxdata",8071=>"Data/blue-paldea-campaign-android/Map8071.rxdata",8079=>"Data/blue-paldea-campaign-android/Map8079.rxdata",8081=>"Data/blue-paldea-campaign-android/Map8081.rxdata",8082=>"Data/blue-paldea-campaign-android/Map8082.rxdata",8083=>"Data/blue-paldea-campaign-android/Map8083.rxdata",8084=>"Data/blue-paldea-campaign-android/Map8084.rxdata",8085=>"Data/blue-paldea-campaign-android/Map8085.rxdata",8086=>"Data/blue-paldea-campaign-android/Map8086.rxdata",8088=>"Data/blue-paldea-campaign-android/Map8088.rxdata",8089=>"Data/blue-paldea-campaign-android/Map8089.rxdata",8090=>"Data/blue-paldea-campaign-android/Map8090.rxdata"}.freeze
  SLOTS={8005=>320,8008=>361,8009=>321,8010=>322,8011=>323,8015=>358,8016=>359,8017=>360,8019=>357,8020=>334,8021=>335,8022=>362,8023=>354,8024=>363,8025=>336,8026=>337,8030=>355,8033=>324,8036=>356,8037=>373,8038=>338,8039=>374,8040=>325,8041=>326,8042=>364,8043=>365,8044=>366,8045=>367,8050=>339,8051=>340,8052=>341,8053=>342,8054=>343,8055=>344,8056=>345,8057=>350,8059=>327,8060=>328,8061=>329,8062=>330,8067=>368,8068=>369,8070=>370,8071=>371,8079=>372,8081=>331,8082=>351,8083=>332,8084=>352,8085=>353,8086=>333,8088=>346,8089=>347,8090=>348}.freeze
  FLOOR={8004=>[[28,28],[29,26],[29,27],[30,25],[30,26],[31,0],[31,1],[31,2],[31,3],[31,4],[31,5],[31,6],[31,7],[31,8],[31,9],[31,10],[31,11],[31,12],[31,13],[31,14],[31,15],[31,16],[31,17],[31,18],[31,19],[31,20],[31,21],[31,22],[31,23],[31,24],[31,25]],8021=>[[18,1],[19,1],[19,2],[20,2],[20,3],[21,3],[21,4],[22,4],[23,4],[23,5],[24,5],[24,6],[25,6],[25,7],[26,7],[27,8],[28,9],[29,10],[30,11],[30,12],[30,20],[30,21],[30,22],[31,22],[31,23],[31,24],[31,25],[31,26],[31,27],[32,27],[32,28],[32,29],[33,30],[36,32],[37,33],[38,34],[39,35],[40,35],[41,35],[42,35],[43,35],[44,35],[45,35],[46,34],[46,35],[47,34],[48,33],[48,34],[49,32],[49,33],[50,29],[50,30],[50,31],[50,32],[51,26],[51,27],[51,28],[51,29],[52,23],[52,24],[52,25],[52,26],[53,20],[53,21],[53,22],[53,23],[54,18],[54,19],[54,20],[55,16],[55,17],[55,18],[56,13],[56,14],[56,15],[56,16],[57,11],[57,12],[57,13],[58,10],[58,11],[59,9],[59,10],[60,9],[61,8],[61,9],[62,7],[62,8],[63,7],[64,6],[64,7],[65,6],[66,6],[67,5],[67,6],[68,5],[69,5],[70,5],[71,4],[71,5],[72,4],[73,4],[74,3],[74,4],[75,3],[76,3]],8022=>[[23,48],[24,48],[25,47],[26,46],[27,44],[30,34],[30,35],[31,33],[31,34],[32,32],[32,33],[33,31],[33,32],[34,30],[34,31],[35,28],[35,29],[35,30],[36,26],[36,27],[36,28],[37,24],[37,25],[37,26],[38,23],[38,24],[39,7],[39,21],[39,22],[39,23],[40,7],[40,8],[40,19],[40,20],[40,21],[41,8],[41,9],[41,10],[41,11],[41,12],[41,13],[41,14],[41,15],[41,16],[41,17],[41,18],[41,19]],8005=>[[0,61],[1,61],[2,61],[3,61],[4,61],[5,61],[6,61],[7,61],[8,61],[9,61],[10,61],[11,61],[12,60],[12,61],[13,60],[14,60],[15,60],[16,59],[16,60],[17,59],[18,59],[19,58],[19,59],[20,58],[21,58],[22,58],[23,58],[24,58],[25,58],[26,58],[40,52],[41,49],[41,50],[41,51],[41,52],[42,45],[42,46],[42,47],[42,48],[42,49],[43,35],[43,36],[43,37],[44,32],[44,33],[44,34],[44,35],[45,29],[45,30],[45,31],[45,32],[46,0],[46,1],[46,2],[46,3],[46,4],[46,5],[46,6],[46,7],[46,8],[46,9],[46,10],[46,11],[46,12],[46,13],[46,14],[46,15],[46,16],[46,17],[46,18],[46,19],[46,20],[46,21],[46,22],[46,23],[46,24],[46,25],[46,26],[46,27],[46,28],[46,29]],8023=>[[0,39],[1,39],[2,38],[2,39],[3,38],[4,38],[5,38],[6,38],[7,37],[7,38],[8,37],[9,37],[10,37],[11,36],[11,37],[12,36],[13,36],[14,36],[15,0],[15,1],[15,2],[15,36],[16,2],[16,3],[16,4],[16,36],[17,4],[17,5],[17,36],[17,37],[18,5],[18,6],[18,37],[19,6],[19,7],[19,37],[20,7],[20,8],[20,37],[21,8],[21,9],[21,37],[22,9],[22,10],[22,37],[23,10],[23,11],[23,37],[24,11],[24,12],[24,37],[25,12],[25,13],[25,37],[25,38],[26,13],[26,14],[26,38],[27,14],[27,15],[27,38],[28,15],[28,16],[28,38],[29,16],[29,17],[29,38],[30,17],[30,18],[30,38],[31,18],[31,19],[31,20],[31,38],[32,20],[32,21],[32,22],[32,38],[32,39],[33,22],[33,23],[33,24],[33,39],[34,24],[34,25],[34,26],[34,27],[34,39],[35,27],[35,28],[35,29],[35,30],[35,31],[35,32],[35,39],[36,32],[36,33],[36,34],[36,35],[36,36],[36,37],[36,39],[37,37],[37,38],[37,39],[38,39],[39,39],[40,39],[41,38],[41,39],[42,38],[43,38],[44,38],[46,37],[47,36],[75,25],[76,25],[76,26],[77,26],[78,26],[79,26],[80,26],[80,27],[81,27],[82,27],[83,27],[83,28],[84,28],[85,28],[86,28],[87,28],[87,29],[88,29],[89,29]],8008=>[[0,21],[1,21],[2,21],[3,21],[16,21],[17,21],[18,21],[19,21],[20,21],[20,22],[21,22],[22,22],[23,22],[24,22],[25,22],[25,23],[26,23],[27,23],[28,23],[29,23],[30,23],[31,23],[32,23],[33,23],[34,23],[35,23],[36,23],[37,23],[38,23],[39,23],[40,23],[40,24],[41,24],[42,24],[43,24],[44,24],[44,25],[45,25],[46,25],[47,25],[48,25],[49,25],[49,26],[50,26],[51,26],[52,26],[53,26],[53,27],[54,27],[55,27]],8038=>[[15,47],[15,48],[16,45],[16,46],[16,47],[17,42],[17,43],[17,44],[17,45],[18,40],[18,41],[18,42],[19,38],[19,39],[19,40],[20,35],[20,36],[20,37],[20,38],[21,35]],8024=>[[13,50],[15,47],[16,45],[23,32],[23,34],[24,31],[24,32],[25,31],[26,31],[26,32],[27,32],[28,32],[29,32],[29,33],[30,33],[31,33],[32,33],[33,33],[34,33],[35,33],[36,33],[37,33],[37,34],[38,34],[39,34],[39,35],[40,35],[41,35],[42,35],[42,36],[43,36],[44,36],[44,37],[45,37],[46,37],[46,38],[47,38],[48,38],[49,38],[50,38],[51,38],[52,38],[53,38],[54,38],[55,38],[56,38],[57,38],[58,38],[59,38]],8025=>[[8,8],[9,8],[10,8],[10,9],[11,9],[12,9],[13,9],[13,10],[14,10],[15,10],[16,10],[16,11],[17,11],[18,11],[19,11],[19,12],[20,12],[21,12],[22,12],[22,13],[23,13],[24,12],[24,13],[25,12],[26,11],[26,12],[27,11],[28,11],[29,10],[29,11],[30,10],[31,9],[31,10],[32,9],[33,9],[34,9],[35,9],[39,12],[42,13]],8018=>[[34,42],[34,43],[34,44],[35,40],[35,41],[35,42],[35,44],[35,45],[36,39],[36,45],[36,46],[37,46],[37,47],[38,47],[38,48],[39,48],[39,49],[40,49],[40,50],[41,50],[41,51],[42,51],[42,52],[43,52],[43,53],[44,53],[44,54],[45,54],[45,55],[46,55],[46,56],[47,56],[48,60],[52,74],[52,75],[52,76],[52,77],[52,78],[52,79],[52,80],[53,68],[53,69],[53,70],[53,71],[54,66],[54,67],[54,68],[55,63],[55,64],[55,65],[55,66]],8017=>[[10,40],[11,40],[12,40],[13,40],[14,40],[15,40],[16,40],[17,40],[18,40],[19,39],[19,40],[20,39],[21,39],[22,39],[23,39],[24,39],[25,39],[26,39],[27,39],[28,38],[28,39],[29,37],[29,38],[30,36],[30,37],[31,30],[31,31],[31,32],[31,33],[31,34],[31,35],[31,36],[32,17],[32,18],[32,19],[32,20],[32,21],[32,22],[32,23],[32,24],[32,25],[32,26],[32,27],[32,28],[32,29],[32,30],[33,10],[33,11],[34,5],[34,8],[35,4],[35,5]],8010=>[[0,26],[1,26]],8020=>[[42,31],[42,32],[43,30],[43,31],[46,27],[47,26],[47,27],[49,27],[52,10],[52,12],[52,28],[53,13],[53,17],[53,18],[53,21],[54,15],[54,29],[55,29],[57,30],[58,30],[59,31],[60,31],[61,31],[62,32],[63,32],[64,32],[65,32],[66,32],[67,32],[70,33],[71,33],[72,33],[73,33],[74,32],[74,33],[75,32],[76,32],[77,32],[78,32],[79,31],[79,32],[80,31],[81,31],[82,31]],8036=>[],8039=>[[0,34],[1,34],[2,34],[3,34],[4,34],[5,34],[6,34],[7,34],[8,34],[9,34],[10,34],[11,34],[12,34],[13,34],[14,34],[15,34],[16,34],[17,34],[18,34],[19,34],[20,34],[21,34],[22,34],[23,34],[24,33],[24,34],[25,33],[26,33],[27,32],[27,33],[28,32],[29,32],[30,32],[31,31],[31,32],[32,31],[33,14],[33,15],[33,31],[34,22],[34,30],[34,31],[35,22],[35,30],[36,22],[36,23],[36,30],[37,23],[37,29],[37,30],[38,23],[38,28],[38,29],[39,23],[39,24],[39,27],[39,28],[40,24],[40,26],[40,27],[41,24],[41,25],[41,26],[42,25]],8040=>[[14,0],[14,1],[14,2],[15,2],[15,3],[15,4],[15,5],[16,5],[16,6],[16,7],[16,8],[17,8],[17,9],[18,9],[18,10],[18,11],[19,11],[19,12],[20,12],[20,13],[20,14],[21,14],[21,15],[21,16],[22,16],[22,17],[23,17],[23,18],[24,18],[25,18],[25,19],[26,19],[27,19],[28,19],[29,19],[30,19],[30,20],[31,20],[32,20],[33,20],[34,20],[35,20],[36,20],[37,19],[37,20],[38,19],[39,19],[42,19],[58,48],[59,47],[60,46],[61,43],[62,42],[62,43],[64,30],[64,31],[65,31],[66,30],[66,31],[67,30],[68,29],[68,30],[69,28],[69,29],[70,28],[71,27],[71,28],[72,27],[73,27],[74,27],[75,26],[75,27],[76,26],[77,26],[78,26]],8011=>[[8,0],[8,1],[8,2],[8,4],[8,5],[9,6],[9,7],[9,8],[10,9]],8026=>[[24,25],[24,26],[24,27],[24,28],[24,29],[24,30],[24,31],[25,22],[25,23],[25,24],[25,25],[25,31],[25,32],[26,13],[26,14],[26,15],[26,19],[26,20],[26,21],[26,22],[26,32],[27,15],[27,16],[27,17],[27,18],[27,19]],8086=>[[14,14],[14,33],[15,14],[15,15],[15,32],[15,33],[16,15],[16,16],[16,31],[16,32],[17,16],[17,17],[17,30],[17,31],[18,17],[18,18],[18,29],[18,30],[19,18],[19,28],[19,29],[20,27],[20,28],[21,26],[21,27],[22,21],[22,22],[22,23],[22,24],[22,25],[22,26],[26,22],[26,26],[26,27],[26,28],[26,29],[27,29],[27,30],[28,30],[28,31],[29,31],[29,32],[30,32],[30,33],[31,33]],8082=>[[9,8],[10,8],[10,9],[10,46],[11,9],[11,10],[11,46],[12,10],[12,46],[13,10],[13,11],[13,46],[14,11],[14,12],[14,46],[15,12],[15,13],[15,46],[16,13],[16,14],[16,44],[16,45],[16,46],[17,14],[17,15],[17,16],[17,40],[17,41],[17,42],[17,43],[17,44],[18,16],[18,17],[18,34],[18,35],[18,36],[18,37],[18,38],[18,39],[18,40],[19,17],[19,18],[19,19],[19,20],[19,21],[19,22],[19,23],[19,24],[19,25],[19,26],[19,27],[19,28],[19,32],[19,33],[19,34]],8084=>[[33,5],[33,8]],8085=>[]}.freeze
  GATES={110=>[8004,31,0,31,1,8021,75,3,4],111=>[8021,76,3,75,3,8004,31,1,2],112=>[8021,18,1,19,1,8022,24,48,6],113=>[8022,23,48,24,48,8021,19,1,6],114=>[8022,39,7,40,7,8005,1,61,6],115=>[8005,0,61,1,61,8022,40,7,6],116=>[8005,46,0,46,1,8023,88,29,4],117=>[8023,89,29,88,29,8005,46,1,2],118=>[8023,0,39,1,39,8008,54,27,4],119=>[8008,55,27,54,27,8023,1,39,6],120=>[8008,0,21,1,21,8038,15,47,8],121=>[8038,15,48,15,47,8008,1,21,6],122=>[8023,15,0,15,1,8024,14,51,6],123=>[8024,13,51,14,51,8023,15,1,2],124=>[8024,59,38,58,38,8025,9,8,6],125=>[8025,8,8,9,8,8024,58,38,4],126=>[8018,52,80,52,79,8017,35,5,2],127=>[8017,35,4,35,5,8018,52,79,8],128=>[8017,10,40,11,40,8010,1,26,6],129=>[8010,0,26,1,26,8017,11,40,6],130=>[8020,52,10,52,11,8036,57,51,4],131=>[8036,58,51,57,51,8020,52,11,2],132=>[8020,82,31,81,31,8039,1,34,6],133=>[8039,0,34,1,34,8020,81,31,4],134=>[8039,33,14,33,15,8040,56,53,8],135=>[8040,56,54,56,53,8039,33,15,2],136=>[8040,14,0,14,1,8011,8,1,2],137=>[8011,8,0,8,1,8040,14,1,2],138=>[8040,78,26,77,26,8026,26,38,8],139=>[8026,26,39,26,38,8040,77,26,4],140=>[8086,14,14,15,14,8085,40,49,6],141=>[8085,39,49,40,49,8086,15,14,6],142=>[8086,14,33,15,33,8084,33,6,2],143=>[8084,33,5,33,6,8086,15,33,6],144=>[8086,31,33,30,33,8082,9,8,6],145=>[8082,8,8,9,8,8086,30,33,4]}.freeze
  RETURNS=[111,113,115,117,119,121,123,125,127,129,131,133,135,137,139,141,143,145].freeze
  ENDINGS={"status"=>"OFFLINE_SMALL_OVERLAY_NO_ACTIVATION","base_android_maps"=>{"8002"=>"cf67d884af2f1102ccc9aae296289b20d093a219c243b64c3b28613560bf6f10","8031"=>"015ad02b07dd034a96ba55af0dcabad6bfe8119352c1626fc1cdd7e7326a3c2c"},"event_count"=>6,"events"=>[{"map"=>8002,"event"=>15,"label"=>"Paldea: Mesagoza trail to the Pokemon League [QA]","at"=>[12,0],"stance"=>[12,1],"category"=>"league","graphic"=>"","type"=>"gate","asset"=>"Data/blue-paldea-endings-android/Event8002-15.rxdata","sha256"=>"e54227021121c7b8afc33dd6e9792ecbf5411eb08e5726f24534c7413220fcb1"},{"map"=>8002,"event"=>16,"label"=>"Paldea: Nemona in Mesagoza final match [QA]","at"=>[50,51],"stance"=>[50,52],"category"=>"league","graphic"=>"trainer_PALDEA_QA_LEAGUE_NEMONA","type"=>"actor","asset"=>"Data/blue-paldea-endings-android/Event8002-16.rxdata","sha256"=>"a0a269121d82f5f0a607345e24a2236f7f28ff4fbdc8b0a8d097941d7da4a56a"},{"map"=>8002,"event"=>19,"label"=>"Paldea: Starfall clavell [QA]","at"=>[47,26],"stance"=>[48,26],"category"=>"star","graphic"=>"PaldeaQAClavell","type"=>"actor","asset"=>"Data/blue-paldea-endings-android/Event8002-19.rxdata","sha256"=>"ae774615b7fe7dd2df7d2e7750e6ed10d5e8a30de804d6937a4d394c1b35fc8d"},{"map"=>8002,"event"=>20,"label"=>"Paldea: Starfall penny [QA]","at"=>[57,25],"stance"=>[57,26],"category"=>"star","graphic"=>"PaldeaQAPenny","type"=>"actor","asset"=>"Data/blue-paldea-endings-android/Event8002-20.rxdata","sha256"=>"8be0f1ba706b7acdaa8c66b502d80770419feff3d8f3813187ac3922ce1cc841"},{"map"=>8002,"event"=>21,"label"=>"Paldea: Starfall thanks [QA]","at"=>[47,40],"stance"=>[48,40],"category"=>"star","graphic"=>"PaldeaQAPenny","type"=>"actor","asset"=>"Data/blue-paldea-endings-android/Event8002-21.rxdata","sha256"=>"73c7043d2b8a3cab715950dee1ad40b66d7b0aa72882903f317a32086bb31364"},{"map"=>8031,"event"=>15,"label"=>"Paldea: Starfall office [QA]","at"=>[17,37],"stance"=>[17,38],"category"=>"star","graphic"=>"PaldeaQAClavell","type"=>"actor","asset"=>"Data/blue-paldea-endings-android/Event8031-15.rxdata","sha256"=>"e53c20345ee2e3caf63845dd6306641251a160c9959cc4b5266fd7a34e91035b"}],"league_corridor"=>{"origin"=>[12,1],"junction"=>[42,46],"donor_route"=>[[12,1],[12,2],[12,3],[12,4],[12,5],[12,6],[12,7],[13,7],[13,8],[13,9],[14,9],[14,10],[14,11],[15,11],[15,12],[15,13],[16,13],[16,14],[16,15],[16,16],[17,16],[17,17],[17,18],[18,18],[18,19],[19,19],[19,20],[19,21],[20,21],[20,22],[20,23],[21,23],[21,24],[22,24],[22,25],[22,26],[23,26],[24,26],[24,27],[24,28],[24,29],[25,29],[25,30],[26,30],[26,31],[26,32],[27,32],[27,33],[28,33],[29,33],[30,33],[31,33],[32,33],[33,33],[34,33],[34,34],[34,35],[34,36],[34,37],[35,37],[35,38],[36,38],[37,38],[38,38],[39,38],[40,38],[41,38],[42,38],[42,39],[42,40],[42,41],[42,42],[42,43],[42,44],[42,45],[42,46]],"floor_384_to_385"=>[[12,1],[12,2],[12,3],[12,4],[12,5],[12,6],[12,7],[13,7],[13,8],[13,9],[14,9],[14,10],[14,11],[15,11],[15,12],[15,13],[16,13],[16,14],[16,15],[16,16],[17,16],[17,17],[17,18],[18,18],[18,19],[19,19],[19,20],[19,21],[20,21],[20,22],[20,23],[21,23],[21,24],[22,24],[22,25],[22,26],[23,26],[24,26],[24,27],[24,28],[24,29],[25,29],[25,30],[26,30],[26,31],[26,32],[27,32],[27,33],[28,33],[29,33],[30,33],[31,33],[32,33],[33,33],[34,33],[34,34],[34,35],[34,36],[34,37],[35,37],[35,38],[36,38],[37,38],[38,38],[39,38],[40,38],[41,38],[42,38],[42,39],[42,40],[42,41],[42,42],[42,43],[42,44],[42,45]]},"gates"=>{"league"=>"eight gym badges and Rika assessment; then four Elite, Geeta, Nemona in order","star"=>"five crew wins before Clavell, followed by Penny at night, the director's office and thanks","receipts_are_from_authored_wins_only"=>true},"unresolved"=>["Original League and Star finale audio beyond verified backups","JoiPlay event rendering and combat","Do not mount unless the five Star crews and eight gym event providers are available"]}.freeze
  END_SHA="5a2b25dbcdcda31d01a285f7c1e53048863d73179fc7954bbb504fec19b490c1".freeze
  GYM_AUDIO={"Audio/BGM/Pokemon SV Gym Leader Battle.ogg"=>"ea118f459f9aa0a14d9af5d0b2d600565d5b0cd64b50560bf19884c9a0dc8c21","Audio/BGM/Pokemon SV Gym Leader Victory.ogg"=>"030bc2c475561ac51deea65dc24126d8659a206ea25832e2407bcdc648fcd44a","Audio/BGM/Blue_Paldea_SV_039.ogg"=>"60bbb248f5ef87091b10fcd45105d6a5f5440989faa5a2f81dcff31a6c395811","Audio/BGM/Blue_Paldea_SV_040.ogg"=>"7f2674c379cb53307b6f20d6a5a34cab5ddddfbbbd2e9e8399374de3f6c456b2"}.freeze
  FIELD={8004=>"Blue_Paldea_Artazon.ogg",8005=>"Blue_Paldea_Levincia.ogg",8006=>"Blue_Paldea_Cascarrafa.ogg",8007=>"Blue_Paldea_Medali_Porto.ogg",8009=>"Blue_Paldea_Medali_Porto.ogg",8010=>"Blue_Paldea_Alfornada.ogg",8011=>"Blue_Paldea_Montenevera.ogg",8018=>"Blue_Paldea_West_Walking.ogg",8019=>"Blue_Paldea_West_Walking.ogg",8020=>"Blue_Paldea_West_Walking.ogg",8034=>"Blue_Paldea_Asado_Walking.ogg",8041=>"Blue_Paldea_Gym_Lobby.ogg",8081=>"Blue_Paldea_BB_Academy.ogg",8083=>"Blue_Paldea_BB_Coastal.ogg",8086=>"Blue_Paldea_BB_Central_Plaza.ogg",8089=>"Blue_Paldea_BB_Dorm_Room.ogg"}.freeze
end
# Loaded exclusively after the signed disposable profile and both geometry banks.
module PaldeaIntegrated
  def self.zoom(id)
    (8059..8062).include?(id) ? 2 : 1
  end
  def self.approved?(id)
    return false unless @ready && OWNERS.key?(id)
    case OWNERS[id]
    when "native" then !!BluePocoPaldeaNative.active?(id)
    when "west"
      row=PaldeaWestRoadDraftProfile.row(id)
      !!(row && row[:map]==PATHS[id] && row[:role].id==SLOTS[id])
    when "private" then !!PaldeaAndroidPrivateCampaign.active?(id)
    else false
    end
  end
  def self.mount!
    @ready=true
    raise "Paldea: geometria divergente" unless OWNERS.keys.all?{|mid|approved?(mid)}
  rescue
    @ready=false
    raise
  end
  def self.enlarge(map)
    w,h=map.width,map.height
    grid=Table.new(2*w,2*h,3)
    (2*w).times do |x|
      (2*h).times do |y|
        3.times {|z|grid[x,y,z]=map.data[x/2,y/2,z]}
      end
    end
    map.width=w*2
    map.height=h*2
    map.data=grid
    map.events.each_value do |ev|
      ev.x*=2
      ev.y*=2
      # The front edge of the tent touches the dry corridor after scaling.
      if w==15 && ev.name.include?(" navi ") && ev.id==1
        ev.x+=1
      elsif ev.id!=3 || ev.name.include?(" navi ")
        ev.y+=1
      end
    end
    map
  end
  def self.add(map,ev)
    raise "Paldea: conflito de evento #{ev.name}" if map.events.key?(ev.id) ||
      map.events.values.any?{|e|e.x==ev.x && e.y==ev.y}
    map.events[ev.id]=ev
  end
  def self.overlay(mid,map)
    return map unless OWNERS.key?(mid)
    if zoom(mid)==2
      enlarge(map)
    elsif [8021,8025,8026,8038].include?(mid)
      ev=map.events.fetch(2)
      cmd=ev.pages.fetch(0).list.select{|c|c.code==201}
      raise "Entrada Star alterada" unless cmd.size==1 && zoom(cmd.first.parameters[1])==2
      cmd.first.parameters[2]*=2
      cmd.first.parameters[3]*=2
    end
    FLOOR.fetch(mid,[]).each do |x,y|
      raise "Piso divergente #{mid} #{x},#{y}" unless
        [384,385].include?(map.data[x,y,0]) && [1,2].all?{|n|map.data[x,y,n]==0} &&
        map.events.values.none?{|e|[e.x,e.y]==[x,y]}
      map.data[x,y,0]=385
    end
    if mid==8028
      raise "Farol alterado" unless map.data[22,9,0]==385
      map.data[22,9,0]=384
      [14,15].each{|n|add(map,load_data(ROOT+"Event8028-#{n}.rxdata"))}
      [[23,9],[23,12]].each{|x,y|raise "Farol" unless map.data[x,y,0]==385}
    end
    GATES.each do |eid,(origin,x,y,sx,sy,dest,dx,dy,dir)|
      next unless mid==origin
      raise "Paldea: piso da passagem" unless [[x,y],[sx,sy]].all?{|u,v|map.data[u,v,0]==385}
      ev=RPG::Event.new(x,y)
      ev.id=eid
      ev.name="Paldea: #{mid} > #{dest}"
      page=ev.pages.fetch(0)
      page.trigger=0
      page.through=true
      page.list=[RPG::EventCommand.new(111,0,[12,"PaldeaIntegrated.cross?(@event_id,get_character(0))"]),
                 RPG::EventCommand.new(201,1,[0,dest,dx,dy,dir,0]),
                 RPG::EventCommand.new(0,1,[]),RPG::EventCommand.new(412,0,[]),RPG::EventCommand.new(0,0,[])]
      add(map,ev)
    end
    map
  end
  def self.cross?(eid,event)
    row=GATES[eid]
    return false unless row && event && $game_map && $game_player && $PokemonGlobal
    mid,x,y,sx,sy,dest=row
    return false unless approved?(mid) && approved?(dest) && $game_map.map_id==mid &&
      $game_map.events[eid].equal?(event) && [event.x,event.y]==[x,y] &&
      [$game_player.x,$game_player.y]==[sx,sy] && event.name=="Paldea: #{mid} > #{dest}" &&
      PaldeaLevinciaStream.adjacent?($game_player,event)
    return true if RETURNS.include?(eid)
    if mid==8086
      return PaldeaIntegrated.campus_open?
    end
    return true if PaldeaTreasureHunt.briefed?($PokemonGlobal)
    pbMessage("Antes de seguir, participe da abertura da Caça ao Tesouro na Academia.")
    false
  end
  module Native
    def read_owned_map(id,&reader)
      map=super
      [8004,8018,8028].include?(id) ? PaldeaIntegrated.overlay(id,map) : map
    end
  end
  module Gates
    def over_trigger?
      row=PaldeaIntegrated::GATES[id]
      return false if row && map.map_id==row[0] && [x,y]==row[1,2] && name=="Paldea: #{row[0]} > #{row[5]}"
      super
    end
  end
end
