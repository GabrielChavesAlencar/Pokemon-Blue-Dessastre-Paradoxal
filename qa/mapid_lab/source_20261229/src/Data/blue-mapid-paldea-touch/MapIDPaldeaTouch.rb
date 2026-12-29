# encoding: UTF-8
# Paldea connection touch and verified contiguous edge lanes. No save edits or invented destinations.
module MapIDPaldeaTouch
  EAST_CELLS=[[12, 1], [13, 1], [29, 2], [9, 4], [10, 4], [4, 5], [5, 5], [7, 5], [9, 5], [10, 5], [28, 5], [29, 5], [58, 5], [59, 5], [72, 5], [73, 5], [4, 6], [5, 6], [7, 6], [28, 6], [29, 6], [37, 6], [38, 6], [50, 6], [51, 6], [54, 6], [55, 6], [72, 6], [73, 6], [19, 7], [37, 7], [38, 7], [50, 7], [51, 7], [9, 8], [10, 8], [21, 8], [22, 8], [5, 10], [6, 10], [24, 10], [25, 10], [43, 10], [44, 10], [5, 11], [6, 11], [34, 11], [36, 11], [37, 11], [43, 11], [44, 11], [51, 11], [52, 11], [2, 12], [3, 12], [2, 13], [3, 13], [4, 16], [5, 16], [13, 16], [34, 16], [35, 16], [59, 16], [60, 16], [13, 17], [25, 17], [78, 17], [25, 18], [26, 18], [74, 18], [75, 18], [36, 21], [37, 21], [77, 21], [78, 21], [36, 22], [37, 22], [61, 22], [74, 22], [75, 22], [77, 22], [78, 22], [61, 23], [71, 25], [78, 25], [79, 25], [44, 26], [61, 26], [62, 26], [75, 26], [76, 26], [44, 27], [75, 27], [76, 27], [49, 28], [50, 28], [68, 28], [71, 28], [68, 29], [71, 29], [53, 35], [53, 36], [50, 37], [51, 37], [50, 38], [51, 38], [59, 38], [60, 38]].freeze
  PURE={
[8002, 6]=>[49, 42, "Paldea: stairs toward the Academy [QA]", "", [0, 8002, 49, 40, 8], "PaldeaOpeningStarField.stair?(@event_id, get_character(0), :up)"],
[8002, 7]=>[49, 41, "Paldea: stairs back to Mesagoza plaza [QA]", "", [0, 8002, 49, 43, 2], "PaldeaOpeningStarField.stair?(@event_id, get_character(0), :down)"],
[8002, 8]=>[49, 24, "Paldea: front door of the Academy [QA]", "", [0, 8031, 20, 19, 8], "PaldeaOpeningAcademy.on_door?(@event_id, get_character(0))"],
[8002, 13]=>[0, 50, "Paldea: west road from Mesagoza [QA]", "", [0, 8013, 64, 30, 4], "PaldeaProvincialTravel.on_gate?(@event_id, get_character(0), :west)"],
[8002, 14]=>[99, 46, "Paldea: east road from Mesagoza [QA]", "", [0, 8014, 3, 25, 6], "PaldeaProvincialTravel.on_gate?(@event_id, get_character(0), :east)"],
[8002, 15]=>[12, 0, "Paldea: Mesagoza trail to the Pokemon League [QA]", "", [0, 8033, 27, 38, 8], "PaldeaVictoryRoad.gate?(@event_id,get_character(0),:city_road,12,1)"],
[8003, 1]=>[40, 24, "Paldea: Cortondo reception entrance [QA]", "", [0, 8003, 90, 19, 8], "PaldeaCortondoTrial.door?(@event_id,get_character(0),:inside)"],
[8003, 2]=>[90, 20, "Paldea: Cortondo reception exit [QA]", "", [0, 8003, 40, 25, 2], "PaldeaCortondoTrial.door?(@event_id,get_character(0),:outside)"],
[8003, 7]=>[68, 26, "Paldea: road back from Cortondo [QA]", "", [0, 8013, 5, 13, 6], "PaldeaProvincialTravel.on_gate?(@event_id,get_character(0),:cortondo_return)"],
[8003, 8]=>[94, 9, "Paldea: Cortondo battle escort [QA]", "", [0, 8003, 34, 18, 6], "PaldeaKatyCourt.enter?(@event_id,get_character(0))"],
[8003, 9]=>[34, 19, "Paldea: return to Cortondo reception [QA]", "", [0, 8003, 94, 10, 2], "PaldeaKatyCourt.leave?(@event_id,get_character(0))"],
[8003, 11]=>[0, 23, "Paldea: Cortondo road to West Province One [QA]", "", [0, 8018, 100, 62, 4], "PaldeaWestOneFromCortondo.guard?(@event_id,get_character(0))"],
[8004, 1]=>[0, 29, "Paldea: South Province Area Three via Artazon [QA]", "", [0, 8014, 60, 18, 4], "PaldeaArtazonRoad.allow?(@event_id,get_character(0))"],
[8004, 13]=>[31, 39, "Paldea: Exit Brassius's court [QA]", "", [0, 8004, 25, 38, 2], "PaldeaArtazonBrassius.leave_court?(@event_id,get_character(0))"],
[8004, 110]=>[31, 0, "Paldea: 8004 > 8021", "", [0, 8021, 75, 3, 4], "PaldeaIntegrated.cross?(@event_id,get_character(0))"],
[8005, 1]=>[49, 52, "Paldea: Levincia gym door [QA]", "", [0, 8005, 114, 20, 8], "PaldeaLevinciaIono.lobby?(@event_id,get_character(0))"],
[8005, 2]=>[114, 21, "Paldea: Exit Levincia reception [QA]", "", [0, 8005, 49, 53, 2], "PaldeaLevinciaIono.leave_lobby?(@event_id,get_character(0))"],
[8005, 4]=>[41, 45, "Paldea: Exit Iono's court [QA]", "", [0, 8005, 115, 10, 2], "PaldeaLevinciaIono.leave_court?(@event_id,get_character(0))"],
[8005, 115]=>[0, 61, "Paldea: 8005 > 8022", "", [0, 8022, 40, 7, 6], "PaldeaIntegrated.cross?(@event_id,get_character(0))"],
[8005, 116]=>[46, 0, "Paldea: 8005 > 8023", "", [0, 8023, 88, 29, 4], "PaldeaIntegrated.cross?(@event_id,get_character(0))"],
[8006, 2]=>[0, 39, "Paldea: Cascarrafa road to Asado [QA]", "", [0, 8034, 80, 31, 4], "PaldeaKofuTransit.guard?(@event_id,get_character(0),:city_to_asado)"],
[8006, 3]=>[86, 21, "Paldea: Exit Cascarrafa reception [QA]", "", [0, 8006, 33, 42, 4], "PaldeaCascarrafaKofu.leave_lobby?(@event_id,get_character(0))"],
[8006, 5]=>[37, 41, "Paldea: Exit Kofu's court [QA]", "", [0, 8006, 87, 10, 2], "PaldeaCascarrafaKofu.leave_court?(@event_id,get_character(0))"],
[8006, 7]=>[63, 67, "Paldea: Cascarrafa southeast road to West Province One [QA]", "", [0, 8018, 46, 6, 2], "PaldeaWestOneCascarrafa.guard?(@event_id,get_character(0))"],
[8007, 4]=>[53, 16, "Paldea: Porto Marinada road to Asado [QA]", "", [0, 8034, 1, 22, 6], "PaldeaKofuTransit.guard?(@event_id,get_character(0),:port_to_asado)"],
[8007, 5]=>[49, 15, "Paldea: Trilha para Medali [QA]", "PaldeaWestRoadSignQA", [0, 8019, 50, 45, 8], "PaldeaWestRoadDraft.allow?(:porto_road,@event_id,get_character(0))"],
[8007, 908]=>[52, 15, "Paldea L5 pass 8007:908", "", [0, 8115, 1, 10, 6], "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))"],
[8008, 119]=>[55, 27, "Paldea: 8008 > 8023", "", [0, 8023, 1, 39, 6], "PaldeaIntegrated.cross?(@event_id,get_character(0))"],
[8008, 120]=>[0, 21, "Paldea: 8008 > 8038", "", [0, 8038, 15, 47, 8], "PaldeaIntegrated.cross?(@event_id,get_character(0))"],
[8008, 900]=>[0, 17, "Paldea L5 pass 8008:900", "", [0, 8110, 25, 26, 8], "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))"],
[8009, 1]=>[29, 40, "Paldea: Medali gym door [QA]", "", [0, 8009, 79, 20, 8], "defined?(PaldeaMedali) && PaldeaMedali.warp?(@event_id,get_character(0),:street_gym,29,41)"],
[8009, 2]=>[43, 32, "Paldea: Treasure Eatery entrance [QA]", "", [0, 8009, 117, 25, 8], "defined?(PaldeaMedali) && PaldeaMedali.warp?(@event_id,get_character(0),:street_eatery,43,33)"],
[8009, 3]=>[79, 21, "Paldea: Exit Medali reception [QA]", "", [0, 8009, 29, 41, 2], "defined?(PaldeaMedali) && PaldeaMedali.warp?(@event_id,get_character(0),:gym_exit,79,20)"],
[8009, 4]=>[117, 26, "Paldea: Exit Treasure Eatery [QA]", "", [0, 8009, 43, 33, 2], "defined?(PaldeaMedali) && PaldeaMedali.warp?(@event_id,get_character(0),:eatery_exit,117,25)"],
[8010, 1]=>[44, 25, "Paldea: Alfornada gym reception door [QA]", "", [0, 8010, 94, 20, 8], "PaldeaAlfornada.door?(@event_id,get_character(0),:door,44,26)"],
[8010, 2]=>[94, 21, "Paldea: Exit Alfornada reception [QA]", "", [0, 8010, 44, 26, 2], "PaldeaAlfornada.door?(@event_id,get_character(0),:exit,94,20)"],
[8010, 129]=>[0, 26, "Paldea: 8010 > 8017", "", [0, 8017, 11, 40, 6], "PaldeaIntegrated.cross?(@event_id,get_character(0))"],
[8011, 1]=>[20, 24, "Paldea: Montenevera gym door [QA]", "", [0, 8011, 77, 20, 8], "PaldeaMontenevera.door?(@event_id,get_character(0),:door,20,25)"],
[8011, 2]=>[77, 21, "Paldea: Return to Montenevera stage [QA]", "", [0, 8011, 20, 25, 2], "PaldeaMontenevera.door?(@event_id,get_character(0),:exit,77,20)"],
[8011, 4]=>[25, 38, "Paldea: Leave Montenevera court [QA]", "", [0, 8011, 24, 36, 4], "PaldeaMontenevera.door?(@event_id,get_character(0),:stage_return,26,38)"],
[8011, 137]=>[8, 0, "Paldea: 8011 > 8040", "", [0, 8040, 14, 1, 2], "PaldeaIntegrated.cross?(@event_id,get_character(0))"],
[8012, 4]=>[36, 25, "Paldea: return to Los Platos north edge [QA]", "", [0, 8001, 24, 1, 2], "PaldeaOpeningNorthRoad.on_road?(@event_id, get_character(0))"],
[8012, 5]=>[32, 12, "Paldea: round the south Center toward the bridge [QA]", "", [0, 8012, 31, 8, 8], "PaldeaOpeningNorthRoad.around_center?(@event_id, get_character(0))"],
[8012, 6]=>[31, 9, "Paldea: return around the south Center [QA]", "", [0, 8012, 32, 13, 2], "PaldeaOpeningNorthRoad.around_center?(@event_id, get_character(0))"],
[8012, 7]=>[31, 0, "Paldea: open south gate to Mesagoza [QA]", "", [0, 8002, 49, 87, 8], "PaldeaOpeningMesagozaGate.on_gate?(@event_id, get_character(0))"],
[8013, 1]=>[65, 30, "Paldea: return from South Province Area Two [QA]", "", [0, 8002, 1, 50, 6], "PaldeaProvincialTravel.on_gate?(@event_id, get_character(0), :west_return)"],
[8013, 2]=>[4, 13, "Paldea: road to Cortondo [QA]", "", [0, 8003, 67, 26, 4], "PaldeaProvincialTravel.on_gate?(@event_id,get_character(0),:cortondo)"],
[8013, 9850]=>[10, 48, "Paldea L5 pass 8013:9850", "", [0, 8092, 19, 2, 2], "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))"],
[8014, 1]=>[2, 25, "Paldea: return from South Province Area Three [QA]", "", [0, 8002, 98, 46, 4], "PaldeaProvincialTravel.on_gate?(@event_id, get_character(0), :east_return)"],
[8014, 7]=>[61, 18, "Paldea: Artazon via South Province Area Three [QA]", "", [0, 8004, 1, 29, 6], "PaldeaArtazonRoad.allow?(@event_id,get_character(0))"],
[8014, 4]=>[42, 12, "Paldea: mouth of Klawf's den [QA]", "", [0, 8014, 86, 18, 8], "PaldeaKlawfDen.guard?(@event_id,get_character(0),:enter,42,13)"],
[8014, 5]=>[86, 19, "Paldea: return from Klawf's den [QA]", "", [0, 8014, 42, 13, 2], "PaldeaKlawfDen.guard?(@event_id,get_character(0),:leave,86,18)"],
[8014, 9851]=>[31, 38, "Paldea L5 pass 8014:9851", "", [0, 8093, 20, 2, 2], "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))"],
[8017, 127]=>[35, 4, "Paldea: 8017 > 8018", "", [0, 8018, 52, 79, 8], "PaldeaIntegrated.cross?(@event_id,get_character(0))"],
[8017, 128]=>[10, 40, "Paldea: 8017 > 8010", "", [0, 8010, 1, 26, 6], "PaldeaIntegrated.cross?(@event_id,get_character(0))"],
[8017, 9860]=>[32, 24, "Paldea L5 pass 8017:9860", "", [0, 8032, 45, 2, 2], "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))"],
[8017, 914]=>[15, 18, "Paldea L5 pass 8017:914", "", [0, 8120, 1, 15, 6], "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))"],
[8017, 915]=>[16, 3, "Paldea L5 pass 8017:915", "", [0, 8120, 28, 7, 4], "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))"],
[8018, 1]=>[101, 62, "Paldea: West Province One road to Cortondo [QA]", "", [0, 8003, 1, 23, 6], "PaldeaWestOneFromCortondo.guard?(@event_id,get_character(0))"],
[8018, 2]=>[46, 5, "Paldea: West Province One trail to Cascarrafa [QA]", "", [0, 8006, 62, 67, 4], "PaldeaWestOneCascarrafa.guard?(@event_id,get_character(0))"],
[8018, 5]=>[18, 26, "Paldea: Legends sky den_in [QA]", "", [0, 8018, 128, 20, 8], "PaldeaLegendsTrail.guard?(:sky,:den_in,@event_id,get_character(0))"],
[8018, 7]=>[128, 21, "Paldea: Legends sky den_out [QA]", "", [0, 8018, 19, 26, 2], "PaldeaLegendsTrail.guard?(:sky,:den_out,@event_id,get_character(0))"],
[8018, 9]=>[76, 13, "Paldea: Starfall segin camp_door [QA]", "", [0, 8058, 5, 5, 8], "PaldeaStarfall.on_camp_transfer?(@event_id,get_character(0),:camp_door,:segin)"],
[8018, 126]=>[52, 80, "Paldea: 8018 > 8017", "", [0, 8017, 35, 5, 2], "PaldeaIntegrated.cross?(@event_id,get_character(0))"],
[8018, 913]=>[43, 75, "Paldea L5 pass 8018:913", "", [0, 8119, 1, 14, 6], "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))"],
[8019, 909]=>[23, 29, "Paldea L5 pass 8019:909", "", [0, 8115, 30, 10, 4], "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))"],
[8019, 9861]=>[37, 26, "Paldea L5 pass 8019:9861", "", [0, 8102, 2, 22, 6], "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))"],
[8019, 9862]=>[42, 25, "Paldea L5 pass 8019:9862", "", [0, 8102, 47, 22, 4], "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))"],
[8020, 130]=>[52, 10, "Paldea: 8020 > 8036", "", [0, 8036, 57, 51, 4], "PaldeaIntegrated.cross?(@event_id,get_character(0))"],
[8020, 132]=>[82, 31, "Paldea: 8020 > 8039", "", [0, 8039, 1, 34, 6], "PaldeaIntegrated.cross?(@event_id,get_character(0))"],
[8020, 3]=>[43, 34, "Paldea: Voltar ao Oeste 2 [QA]", "PaldeaWestRoadSignQA", [0, 8019, 63, 13, 4], "PaldeaWestRoadDraft.allow?(:from_west2,@event_id,get_character(0))"],
[8020, 910]=>[56, 9, "Paldea L5 pass 8020:910", "", [0, 8116, 10, 25, 8], "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))"],
[8021, 2]=>[33, 27, "Paldea: Starfall schedar camp_door [QA]", "", [0, 8059, 14, 12, 8], "PaldeaStarfall.on_camp_transfer?(@event_id,get_character(0),:camp_door,:schedar)"],
[8021, 111]=>[76, 3, "Paldea: 8021 > 8004", "", [0, 8004, 31, 1, 2], "PaldeaIntegrated.cross?(@event_id,get_character(0))"],
[8021, 112]=>[18, 1, "Paldea: 8021 > 8022", "", [0, 8022, 24, 48, 6], "PaldeaIntegrated.cross?(@event_id,get_character(0))"],
[8021, 9871]=>[79, 11, "Paldea L5 pass 8021:9871", "", [0, 8141, 6, 2, 2], "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))"],
[8022, 113]=>[23, 48, "Paldea: 8022 > 8021", "", [0, 8021, 19, 1, 6], "PaldeaIntegrated.cross?(@event_id,get_character(0))"],
[8022, 114]=>[39, 7, "Paldea: 8022 > 8005", "", [0, 8005, 1, 61, 6], "PaldeaIntegrated.cross?(@event_id,get_character(0))"],
[8022, 9870]=>[42, 10, "Paldea L5 pass 8022:9870", "", [0, 8140, 5, 2, 2], "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))"],
[8023, 1]=>[66, 25, "Paldea: Legends steel den_in [QA]", "", [0, 8023, 124, 20, 8], "PaldeaLegendsTrail.guard?(:steel,:den_in,@event_id,get_character(0))"],
[8023, 9]=>[124, 21, "Paldea: Legends steel den_out [QA]", "", [0, 8023, 65, 25, 2], "PaldeaLegendsTrail.guard?(:steel,:den_out,@event_id,get_character(0))"],
[8023, 117]=>[89, 29, "Paldea: 8023 > 8005", "", [0, 8005, 46, 1, 2], "PaldeaIntegrated.cross?(@event_id,get_character(0))"],
[8023, 118]=>[0, 39, "Paldea: 8023 > 8008", "", [0, 8008, 54, 27, 4], "PaldeaIntegrated.cross?(@event_id,get_character(0))"],
[8023, 122]=>[15, 0, "Paldea: 8023 > 8024", "", [0, 8024, 14, 51, 6], "PaldeaIntegrated.cross?(@event_id,get_character(0))"],
[8024, 123]=>[13, 51, "Paldea: 8024 > 8023", "", [0, 8023, 15, 1, 2], "PaldeaIntegrated.cross?(@event_id,get_character(0))"],
[8024, 124]=>[59, 38, "Paldea: 8024 > 8025", "", [0, 8025, 9, 8, 6], "PaldeaIntegrated.cross?(@event_id,get_character(0))"],
[8024, 977]=>[24, 1, "Paldea L5 pass 8024:977", "", [0, 8135, 24, 42, 8], "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))"],
[8024, 907]=>[52, 24, "Paldea L5 pass 8024:907", "", [0, 8114, 13, 21, 8], "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))"],
[8025, 2]=>[59, 18, "Paldea: Starfall caph camp_door [QA]", "", [0, 8062, 16, 12, 8], "PaldeaStarfall.on_camp_transfer?(@event_id,get_character(0),:camp_door,:caph)"],
[8025, 125]=>[8, 8, "Paldea: 8025 > 8024", "", [0, 8024, 58, 38, 4], "PaldeaIntegrated.cross?(@event_id,get_character(0))"],
[8025, 906]=>[28, 21, "Paldea L5 pass 8025:906", "", [0, 8113, 15, 22, 8], "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))"],
[8026, 2]=>[25, 11, "Paldea: Starfall ruchbah camp_door [QA]", "", [0, 8061, 8, 10, 8], "PaldeaStarfall.on_camp_transfer?(@event_id,get_character(0),:camp_door,:ruchbah)"],
[8026, 139]=>[26, 39, "Paldea: 8026 > 8040", "", [0, 8040, 77, 26, 4], "PaldeaIntegrated.cross?(@event_id,get_character(0))"],
[8027, 2]=>[6, 7, "Cabo Poco stairs [QA]", "", [0, 8027, 52, 14, 2], nil],
[8027, 3]=>[52, 13, "Cabo Poco stairs [QA]", "", [0, 8027, 7, 7, 6], nil],
[8028, 3]=>[19, 46, "Paldea: cliff discovery [QA]", "", [0, 8028, 11, 58, 8], "PaldeaOpeningCovePath.descend?(@event_id, get_character(0))"],
[8028, 4]=>[12, 59, "Paldea: temporary cove return [QA]", "", [0, 8028, 20, 46, 6], "PaldeaOpeningCovePath.retreat?(@event_id, get_character(0))"],
[8028, 8]=>[33, 19, "Paldea: one-way drop to lighthouse road [QA]", "", [0, 8028, 32, 19, 4], "PaldeaOpeningLedge.drop?(@event_id, get_character(0))"],
[8028, 11]=>[24, 7, "Paldea: ladder up to lighthouse lookout [QA]", "", [0, 8028, 24, 2, 8], "PaldeaOpeningLighthouse.climb_up?(@event_id, get_character(0))"],
[8028, 12]=>[23, 2, "Paldea: ladder down from lighthouse lookout [QA]", "", [0, 8028, 24, 8, 2], "PaldeaOpeningLighthouse.climb_down?(@event_id, get_character(0))"],
[8028, 14]=>[22, 9, "Paldea: Legends story enter [QA]", "", [0, 8030, 10, 19, 8], "PaldeaLegendsTrail.guard?(:story,:enter,@event_id,get_character(0))"],
[8030, 1]=>[9, 19, "Paldea: Legends story leave [QA]", "", [0, 8028, 23, 9, 2], "PaldeaLegendsTrail.guard?(:story,:leave,@event_id,get_character(0))"],
[8031, 1]=>[20, 20, "Paldea: return to the Academy stairway [QA]", "", [0, 8002, 49, 25, 2], "PaldeaOpeningAcademy.on_door?(@event_id, get_character(0))"],
[8031, 3]=>[56, 17, "Paldea: Academy return from homeroom [QA]", "", [0, 8031, 21, 10, 8], "PaldeaAcademyTravel.on_return?(@event_id, get_character(0), :homeroom)"],
[8031, 5]=>[77, 41, "Paldea: Academy return from staff [QA]", "", [0, 8031, 21, 10, 8], "PaldeaAcademyTravel.on_return?(@event_id, get_character(0), :staff)"],
[8031, 7]=>[88, 18, "Paldea: Academy return from cafeteria [QA]", "", [0, 8031, 21, 10, 8], "PaldeaAcademyTravel.on_return?(@event_id, get_character(0), :cafeteria)"],
[8031, 9]=>[16, 43, "Paldea: Academy return from director [QA]", "", [0, 8031, 21, 10, 8], "PaldeaAcademyTravel.on_return?(@event_id, get_character(0), :director)"],
[8031, 11]=>[47, 39, "Paldea: Academy return from dorm [QA]", "", [0, 8031, 21, 10, 8], "PaldeaAcademyTravel.on_return?(@event_id, get_character(0), :dorm)"],
[8032, 1]=>[45, 1, "Paldea L5 pass 8032:1", "", [0, 8017, 33, 24, 6], "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))"],
[8033, 1]=>[27, 39, "Paldea: Return to Mesagoza from the League [QA]", "", [0, 8002, 12, 1, 2], "PaldeaVictoryRoad.gate?(@event_id,get_character(0),:welcome,27,38)"],
[8033, 2]=>[29, 15, "Paldea: Pokemon League front door [QA]", "", [0, 8033, 77, 17, 8], "PaldeaVictoryRoad.gate?(@event_id,get_character(0),:desk_entry,29,16)"],
[8033, 3]=>[77, 18, "Paldea: Exit Rika interview room [QA]", "", [0, 8033, 29, 16, 2], "PaldeaVictoryRoad.gate?(@event_id,get_character(0),:desk_exit,77,17)"],
[8033, 4]=>[77, 3, "Paldea: Door to the Elite Test [QA]", "", [0, 8033, 116, 24, 8], "PaldeaVictoryRoad.gate?(@event_id,get_character(0),:elite_entry,77,4)"],
[8033, 5]=>[116, 25, "Paldea: Return to the interview hall [QA]", "", [0, 8033, 77, 4, 2], "PaldeaVictoryRoad.gate?(@event_id,get_character(0),:elite_exit,116,24)"],
[8033, 6]=>[116, 3, "Paldea: Door to the Champion terrace [QA]", "", [0, 8033, 46, 11, 8], "PaldeaVictoryRoad.gate?(@event_id,get_character(0),:terrace_entry,116,4)"],
[8033, 7]=>[47, 11, "Paldea: Return from the Champion terrace [QA]", "", [0, 8033, 116, 4, 2], "PaldeaVictoryRoad.gate?(@event_id,get_character(0),:terrace_exit,47,10)"],
[8034, 1]=>[81, 31, "Paldea: Asado road to Cascarrafa [QA]", "", [0, 8006, 1, 39, 6], "PaldeaKofuTransit.guard?(@event_id,get_character(0),:asado_to_city)"],
[8034, 2]=>[0, 22, "Paldea: Asado road to Porto Marinada [QA]", "", [0, 8007, 52, 16, 4], "PaldeaKofuTransit.guard?(@event_id,get_character(0),:asado_to_port)"],
[8034, 6]=>[34, 27, "Paldea: Sour Herba chamber entrance [QA]", "", [0, 8034, 101, 20, 8], "PaldeaAsadoTitan.guard?(@event_id,get_character(0),:enter,34,28)"],
[8034, 7]=>[101, 21, "Paldea: Sour Herba chamber return [QA]", "", [0, 8034, 34, 28, 2], "PaldeaAsadoTitan.guard?(@event_id,get_character(0),:leave,101,20)"],
[8034, 975]=>[1, 15, "Paldea L5 pass 8034:975", "", [0, 8134, 40, 15, 4], "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))"],
[8036, 5]=>[37, 30, "Paldea: Legends dragon den_in [QA]", "", [0, 8036, 100, 20, 8], "PaldeaLegendsTrail.guard?(:dragon,:den_in,@event_id,get_character(0))"],
[8036, 7]=>[100, 21, "Paldea: Legends dragon den_out [QA]", "", [0, 8036, 37, 31, 2], "PaldeaLegendsTrail.guard?(:dragon,:den_out,@event_id,get_character(0))"],
[8036, 131]=>[58, 51, "Paldea: 8036 > 8020", "", [0, 8020, 52, 11, 2], "PaldeaIntegrated.cross?(@event_id,get_character(0))"],
[8036, 903]=>[80, 12, "Paldea L5 pass 8036:903", "", [0, 8111, 1, 12, 6], "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))"],
[8036, 904]=>[58, 1, "Paldea L5 pass 8036:904", "", [0, 8112, 35, 25, 8], "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))"],
[8036, 912]=>[54, 46, "Paldea L5 pass 8036:912", "", [0, 8118, 19, 22, 8], "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))"],
[8037, 905]=>[38, 29, "Paldea L5 pass 8037:905", "", [0, 8112, 1, 15, 6], "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))"],
[8038, 2]=>[55, 11, "Paldea: Starfall navi camp_door [QA]", "", [0, 8060, 8, 12, 8], "PaldeaStarfall.on_camp_transfer?(@event_id,get_character(0),:camp_door,:navi)"],
[8038, 121]=>[15, 48, "Paldea: 8038 > 8008", "", [0, 8008, 1, 21, 6], "PaldeaIntegrated.cross?(@event_id,get_character(0))"],
[8039, 133]=>[0, 34, "Paldea: 8039 > 8020", "", [0, 8020, 81, 31, 4], "PaldeaIntegrated.cross?(@event_id,get_character(0))"],
[8039, 134]=>[33, 14, "Paldea: 8039 > 8040", "", [0, 8040, 56, 53, 8], "PaldeaIntegrated.cross?(@event_id,get_character(0))"],
[8039, 901]=>[46, 27, "Paldea L5 pass 8039:901", "", [0, 8110, 8, 6, 2], "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))"],
[8040, 1]=>[61, 36, "Paldea: Glaseado gym entrance [QA]", "", [0, 8041, 16, 18, 8], "PaldeaGlaseado.gate?(@event_id,get_character(0),:door,61,37)"],
[8040, 2]=>[60, 32, "Paldea: Glaseado upper trail door [QA]", "", [0, 8041, 13, 11, 8], "PaldeaGlaseado.gate?(@event_id,get_character(0),:lobby_high,60,31)"],
[8040, 135]=>[56, 54, "Paldea: 8040 > 8039", "", [0, 8039, 33, 15, 2], "PaldeaIntegrated.cross?(@event_id,get_character(0))"],
[8040, 136]=>[14, 0, "Paldea: 8040 > 8011", "", [0, 8011, 8, 1, 2], "PaldeaIntegrated.cross?(@event_id,get_character(0))"],
[8040, 138]=>[78, 26, "Paldea: 8040 > 8026", "", [0, 8026, 26, 38, 8], "PaldeaIntegrated.cross?(@event_id,get_character(0))"],
[8040, 902]=>[1, 18, "Paldea L5 pass 8040:902", "", [0, 8111, 33, 11, 4], "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))"],
[8040, 911]=>[26, 23, "Paldea L5 pass 8040:911", "", [0, 8116, 30, 1, 2], "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))"],
[8050, 4]=>[23, 24, "Paldea: Zero Gate to West Three [QA]", "", [0, 8020, 45, 42, 8], nil],
[8058, 1]=>[5, 4, "Paldea: Starfall segin camp_exit [QA]", "", [0, 8018, 76, 14, 2], "PaldeaStarfall.on_camp_transfer?(@event_id,get_character(0),:camp_exit,:segin)"],
[8059, 1]=>[14, 11, "Paldea: Starfall schedar camp_exit [QA]", "", [0, 8021, 33, 28, 2], "PaldeaStarfall.on_camp_transfer?(@event_id,get_character(0),:camp_exit,:schedar)"],
[8060, 1]=>[5, 12, "Paldea: Starfall navi camp_exit [QA]", "", [0, 8038, 55, 12, 2], "PaldeaStarfall.on_camp_transfer?(@event_id,get_character(0),:camp_exit,:navi)"],
[8061, 1]=>[8, 9, "Paldea: Starfall ruchbah camp_exit [QA]", "", [0, 8026, 25, 12, 2], "PaldeaStarfall.on_camp_transfer?(@event_id,get_character(0),:camp_exit,:ruchbah)"],
[8062, 1]=>[16, 11, "Paldea: Starfall caph camp_exit [QA]", "", [0, 8025, 59, 19, 2], "PaldeaStarfall.on_camp_transfer?(@event_id,get_character(0),:camp_exit,:caph)"],
[8092, 1]=>[19, 1, "Paldea L5 pass 8092:1", "", [0, 8013, 10, 47, 8], "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))"],
[8092, 4]=>[42, 16, "Paldea L5 pass 8092:4", "", [0, 8096, 4, 10, 6], "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))"],
[8092, 5]=>[1, 33, "Paldea L5 pass 8092:5", "", [0, 8119, 34, 6, 4], "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))"],
[8093, 1]=>[20, 1, "Paldea L5 pass 8093:1", "", [0, 8014, 31, 37, 8], "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))"],
[8093, 2]=>[39, 26, "Paldea L5 pass 8093:2", "", [0, 8094, 2, 11, 6], "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))"],
[8093, 4]=>[40, 10, "Paldea L5 pass 8093:4", "", [0, 8097, 13, 20, 8], "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))"],
[8094, 1]=>[1, 11, "Paldea L5 pass 8094:1", "", [0, 8093, 38, 26, 4], "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))"],
[8094, 971]=>[34, 41, "Paldea L5 pass 8094:971", "", [0, 8130, 34, 1, 2], "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))"],
[8096, 1]=>[3, 10, "Paldea L5 pass 8096:1", "", [0, 8092, 41, 16, 4], "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))"],
[8097, 1]=>[13, 21, "Paldea L5 pass 8097:1", "", [0, 8093, 39, 10, 4], "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))"],
[8102, 1]=>[1, 22, "Paldea L5 pass 8102:1", "", [0, 8019, 37, 27, 2], "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))"],
[8102, 2]=>[48, 22, "Paldea L5 pass 8102:2", "", [0, 8019, 43, 25, 6], "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))"],
[8103, 1]=>[31, 12, "Paldea L5 pass 8103:1", "", [0, 8104, 9, 3, 2], "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))"],
[8103, 2]=>[0, 16, "Paldea L5 pass 8103:2", "", [0, 8105, 12, 14, 8], "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))"],
[8104, 2]=>[9, 16, "Paldea L5 pass 8104:2", "", [0, 8023, 47, 17, 2], "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))"],
[8104, 1]=>[9, 2, "Paldea L5 pass 8104:1", "", [0, 8103, 30, 12, 4], "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))"],
[8105, 2]=>[7, 1, "Paldea L5 pass 8105:2", "", [0, 8023, 48, 9, 2], "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))"],
[8105, 1]=>[12, 15, "Paldea L5 pass 8105:1", "", [0, 8103, 1, 16, 6], "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))"],
[8110, 1]=>[25, 27, "Paldea L5 pass 8110:1", "", [0, 8008, 1, 17, 6], "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))"],
[8110, 2]=>[8, 5, "Paldea L5 pass 8110:2", "", [0, 8039, 45, 27, 4], "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))"],
[8111, 1]=>[34, 11, "Paldea L5 pass 8111:1", "", [0, 8040, 2, 18, 6], "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))"],
[8111, 2]=>[0, 12, "Paldea L5 pass 8111:2", "", [0, 8036, 79, 12, 4], "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))"],
[8112, 1]=>[35, 26, "Paldea L5 pass 8112:1", "", [0, 8036, 58, 2, 2], "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))"],
[8112, 2]=>[0, 15, "Paldea L5 pass 8112:2", "", [0, 8037, 38, 30, 2], "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))"],
[8112, 3]=>[3, 12, "Paldea L5 pass 8112:3", "", [0, 8117, 39, 12, 4], "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))"],
[8113, 1]=>[15, 23, "Paldea L5 pass 8113:1", "", [0, 8025, 29, 21, 6], "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))"],
[8114, 1]=>[13, 22, "Paldea L5 pass 8114:1", "", [0, 8024, 52, 25, 2], "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))"],
[8115, 1]=>[0, 10, "Paldea L5 pass 8115:1", "", [0, 8007, 51, 15, 4], "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))"],
[8115, 2]=>[31, 10, "Paldea L5 pass 8115:2", "", [0, 8019, 24, 29, 6], "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))"],
[8116, 1]=>[10, 26, "Paldea L5 pass 8116:1", "", [0, 8020, 56, 10, 2], "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))"],
[8116, 2]=>[30, 0, "Paldea L5 pass 8116:2", "", [0, 8040, 26, 22, 8], "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))"],
[8117, 1]=>[40, 12, "Paldea L5 pass 8117:1", "", [0, 8112, 4, 12, 6], "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))"],
[8118, 1]=>[19, 23, "Paldea L5 pass 8118:1", "", [0, 8036, 54, 47, 2], "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))"],
[8119, 1]=>[0, 14, "Paldea L5 pass 8119:1", "", [0, 8018, 43, 74, 8], "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))"],
[8119, 2]=>[35, 6, "Paldea L5 pass 8119:2", "", [0, 8092, 2, 33, 6], "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))"],
[8120, 1]=>[0, 15, "Paldea L5 pass 8120:1", "", [0, 8017, 16, 18, 6], "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))"],
[8120, 2]=>[29, 7, "Paldea L5 pass 8120:2", "", [0, 8017, 17, 3, 6], "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))"],
[8130, 981]=>[34, 0, "Paldea L5 pass 8130:981", "", [0, 8094, 34, 40, 8], "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))"],
[8131, 982]=>[54, 35, "Paldea L5 pass 8131:982", "", [0, 8134, 1, 35, 6], "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))"],
[8132, 983]=>[0, 35, "Paldea L5 pass 8132:983", "", [0, 8141, 19, 15, 4], "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))"],
[8133, 984]=>[0, 21, "Paldea L5 pass 8133:984", "", [0, 8135, 40, 21, 4], "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))"],
[8134, 985]=>[41, 15, "Paldea L5 pass 8134:985", "", [0, 8034, 2, 15, 6], "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))"],
[8134, 976]=>[0, 35, "Paldea L5 pass 8134:976", "", [0, 8131, 53, 35, 4], "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))"],
[8135, 987]=>[24, 43, "Paldea L5 pass 8135:987", "", [0, 8024, 24, 2, 2], "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))"],
[8135, 978]=>[41, 21, "Paldea L5 pass 8135:978", "", [0, 8133, 1, 21, 6], "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))"],
[8140, 1]=>[5, 1, "Paldea L5 pass 8140:1", "", [0, 8022, 42, 9, 8], "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))"],
[8141, 1]=>[6, 1, "Paldea L5 pass 8141:1", "", [0, 8021, 79, 10, 8], "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))"],
[8141, 973]=>[20, 15, "Paldea L5 pass 8141:973", "", [0, 8132, 1, 35, 6], "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))"],
[8023, 9863] => [47, 16, "Paldea L5 pass 8023:9863", "PaldeaL5CristobalBocaPedreira", [0, 8104, 9, 15, 8], "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))"],
[8023, 9864] => [48, 8, "Paldea L5 pass 8023:9864", "PaldeaL5CristobalBocaPedreira", [0, 8105, 7, 2, 2], "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))"],
[8040, 9872] => [68, 41, "Paldea L5 pass 8040:9872", "PaldeaL5CristobalBocaPedreira", [0, 8101, 53, 34, 8], "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))"],
[8101, 1] => [53, 35, "Paldea L5 pass 8101:1", "PaldeaL5CristobalBocaPedreira", [0, 8040, 68, 42, 2], "PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))"]
  }.freeze
  EAST_PINS={"Graphics/Pictures/PaldeaApproved8021/000.png"=>"4e445b32289875873438819bdb74819e7914d38745276c239f6673b053c68e15","Graphics/Pictures/PaldeaApproved8021/001.png"=>"3522bff769bf1f8ccf48d8e1fedf78417e91eaf220576618def0f9f1c8d1254f","Graphics/Pictures/PaldeaApproved8021/002.png"=>"7a36da371eae0356d2dafad0f7c5daeeb6897c4959ecf8317dd3b0877a3d4d0f","Graphics/Pictures/PaldeaApproved8021/003.png"=>"7e85d3442dc4befa4014fd793f0ad1370d6247449398a19ea0b6836bdde76e7c","Graphics/Pictures/PaldeaApproved8021/004.png"=>"df7c3146cfc0248a3c3ad3fc5095c62bc22ae6203be83bd1a66a4db751e8849e","Graphics/Pictures/PaldeaApproved8021/006.png"=>"4f6ba96a695bd3765baba529978e30bcf8a28c8c92e65a3912bdb3cc99e744cd","Graphics/Pictures/PaldeaApproved8021/007.png"=>"1c3c2da762772ee45929ddb60bd84ad9e17b3e0703381ecacde3a781d8b49172","Graphics/Pictures/PaldeaApproved8021/008.png"=>"e53d852b5487235e8ee091e0d9814eee0e49c183565f14cfbb0402492fbd3345","Graphics/Pictures/PaldeaApproved8021/009.png"=>"14ec4a95ed223458f45dd9d7cf8bd88f5e6325c65e087e90c2db28703dd8a65b","Graphics/Pictures/PaldeaApproved8021/010.png"=>"dda070b8b0e89492c5a4060d295db2d83f56f1ab84de3655db3fdf9078ca5cef","Graphics/Pictures/PaldeaApproved8021/015.png"=>"14e6d7fca0960fd80499effe6fa2ad2f91693506bfae9d90d9ee23d196aa296e","Data/blue-paldea-campaign-android/Map8021.rxdata"=>"47a3d9f80d635aee61c466f84e3f9616ae86b87d311419af3fac31b6d93398f8"}.freeze
  DIRECTIONS={2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.freeze
  def self.installed?; @installed==true; end
  def self.pure?(ev)
    return false unless ev && (r=PURE[[ev.map_id,ev.id]]) && [ev.x,ev.y,ev.name]==r[0,3]
    p=ev.instance_variable_get(:@page)
    return false unless p && p.trigger==0 && p.list.equal?(ev.list) && p.graphic.character_name==r[3] && ev.character_name==r[3] &&
      p.list.all?{|c|[0,111,201,412].include?(c.code)}
    to=p.list.select{|c|c.code==201}
    tests=p.list.select{|c|c.code==111}
    to.length==1 && to[0].parameters[0,5]==r[4] &&
      (r[5] ? tests.length==1 && tests[0].parameters==[12,r[5]] : tests.empty?)
  rescue StandardError,ScriptError
    false
  end
  def self.ctx?(hero)
    installed? && MapIDPaldeaEventFixes.live_context?(hero) &&
      !hero.moving? && !hero.jumping? && !pbMapInterpreterRunning? &&
      (8000..8199).include?($game_map.map_id)
  end
  def self.ahead(hero,dir)
    return nil unless ctx?(hero) && DIRECTIONS[dir]
    dx,dy=DIRECTIONS[dir]
    $game_map.events.values.find{|ev| [ev.x,ev.y]==[hero.x+dx,hero.y+dy] &&
      pure?(ev) && !MapIDPaldeaEventFixes.step_row(ev)}
  end
  def self.dry?(live,x,y,except=nil)
    MapIDPaldeaConnections.dry_floor?(live,x,y) && MapIDPaldeaConnections.free?(live,x,y,except)
  end
  def self.edge?(live,row,key)
    x,y,sx,sy=row[0,4]
    raw=live.instance_variable_get(:@map)
    return false unless raw
    return true if key==[8021,111]
    return false unless (8000..8141).include?(live.map_id)
    (x==0 && sx==1)||(x==raw.width-1 && sx==x-1)||(y==0 && sy==1)||(y==raw.height-1 && sy==y-1)
  end
  # A seam may occupy every contiguous dry cell of that side; never cross a blocked cell,
  # an unrelated event, or a native map edge whose destination is not authored.
  def self.lane(live,row,key,hero,dir)
    dx,dy=DIRECTIONS[dir] || [0,0]
    return nil unless [row[0]-row[2],row[1]-row[3]]==[dx,dy] && edge?(live,row,key)
    return nil unless [:integrated,:seam,:l5].include?(row[8])
    return nil if row[8]==:l5 && PaldeaL5ExpansionQA.gate_event(*key)[12]!=:dry
    x,y,sx,sy=row[0,4]
    off=dx==0 ? hero.x-sx : hero.y-sy
    return nil if off==0 || (dx==0 ? hero.y!=sy : hero.x!=sx)
    sign=off<0 ? -1 : 1
    1.upto(off.abs) do |n|
      a,b=dx==0 ? [sign*n,0] : [0,sign*n]
      return nil unless dry?(live,sx+a,sy+b) && dry?(live,x+a,y+b)
    end
    [hero.x+dx,hero.y+dy,hero.x,hero.y].freeze
  rescue StandardError,ScriptError
    nil
  end
  # South Province Area 3: right half of effective 136x48 map is Klawf chamber,
  # not geography. The visible exterior ends at column 67 (atlas P16).
  # Preserve the red perimeter and transfer when touching it from dry 66.
  def self.artazon_edge?(hero,dir)
    return false unless ctx?(hero) && $game_map.map_id==8014 && dir==6 && hero.x==66 &&
      hero.y.between?(1,46)
    raw=$game_map.instance_variable_get(:@map)
    return false unless [raw.width,raw.height]==[136,48]
    ev=$game_map.events[7]
    pure?(ev) && ev.name=="Paldea: Artazon via South Province Area Three [QA]" &&
      dry?($game_map,66,hero.y) &&
      [0,1,2].map{|z|raw.data[67,hero.y,z]}==[384,0,0]
  end
  def self.dispatch_edge(hero)
    return false unless artazon_edge?(hero,hero.direction)
    ev=$game_map.events[7]
    @edge=[hero,$game_map,ev,hero.x,hero.y]
    ev.start
    !!ev.starting
  end
  def self.consume_edge(id,event)
    t=@edge
    @edge=nil
    return false unless t && id==7 && t[0].equal?($game_player) &&
      t[1].equal?($game_map) && t[2].equal?(event) && [t[3],t[4]]==[$game_player.x,$game_player.y] &&
      $game_player.direction==6 && $game_map.events[id].equal?(event) &&
      pbMapInterpreter && pbMapInterpreter.running? && pbMapInterpreter.instance_variable_get(:@event_id)==id
    true
  end
  module ArtazonGuard
    def allow?(id,event)
      return super unless MapIDPaldeaTouch.consume_edge(id,event)
      return false unless PaldeaArtazonRoad::H::F.owner?($game_map,event,id,PaldeaArtazonRoad::LINKS[8014].last)
      return true if PaldeaArtazonRoad::H.briefed?($PokemonGlobal)
      pbMessage("Participe do anÃƒÂºncio da CaÃƒÂ§a ao Tesouro antes de seguir.")
      false
    end
  end
  module Expanded
    def native_row?(key,row)
      if row[8]==:l5 && (old=PaldeaL5ExpansionQA.gate_event(*key))
        return old[0,10]==[*key,*row[0,8]] && [:dry,:surf].include?(old[12])
      end
      super
    end
    def walk_before(hero,dir)
      ticket=super
      return ticket if ticket
      return nil unless MapIDPaldeaTouch.ctx?(hero) && DIRECTIONS[dir]
      live=$game_map
      dx,dy=DIRECTIONS[dir]
      rows=MapIDPaldeaEventFixes::ROWS.select{|k,r|k[0]==live.map_id}
      rows.each do |key,row|
        ev=live.events[key[1]]
        next unless ev && step_row(ev).equal?(row)
        next if row[8]==:kit
        lane=nil
        if [hero.x+dx,hero.y+dy]==row[0,2]
          lane=[*row[0,2],hero.x,hero.y].freeze
        else
          lane=MapIDPaldeaTouch.lane(live,row,key,hero,dir)
        end
        return [hero,live,ev,row,dir,lane].freeze if lane
      end
      nil
    end
    def finish(hero)
      ticket=@walk
      return super unless ticket && ticket.length==6
      h,live,ev,row,dir,lane=ticket
      valid=h.equal?(hero) && live_context?(hero) && !hero.moving? && !hero.jumping? &&
        hero.instance_variable_get(:@moved_this_frame) && live.equal?($game_map) &&
        [hero.x,hero.y]==lane[0,2] && hero.direction==dir && !pbMapInterpreterRunning? &&
        live.events[ev.id].equal?(ev) && step_row(ev).equal?(row) &&
        MapIDPaldeaConnections.free?(live,*lane[0,2],ev.id)
      if valid
        @dispatch=ticket; @walk=nil
        begin
          ev.start
          yield
        ensure
          @dispatch=nil
        end
      else
        @walk=nil unless hero.moving?
        yield
      end
    end
  end
  def self.clear_edge; @edge=nil; end
  module Player
    def moveto(*args,&block)
      MapIDPaldeaTouch.clear_edge
      super
    end
    def move_generic(dir,*args,&block)
      # On an actual directional attempt, start a pure transfer using its authored
      # adjacent coordinate (including physically blocked doorway/ladder tiles).
      if MapIDPaldeaTouch.ctx?(self) && direction==dir
        return nil if MapIDPaldeaTouch.dispatch_edge(self)
        ev=MapIDPaldeaTouch.ahead(self,dir)
        if ev
          ev.start
          return nil if ev.starting
        end
      end
      super
    end
    def update_event_triggering(*args,&block)
      ret=super
      if instance_variable_get(:@moved_this_frame) && MapIDPaldeaTouch.ctx?(self)
        ev=MapIDPaldeaTouch.ahead(self,direction)
        ev.start if ev
      end
      ret
    end
  end
  def self.open_east!(live)
    return false unless @east_ready && live && live.map_id==8021
    raw=live.instance_variable_get(:@map)
    return false unless raw && [raw.width,raw.height]==[96,52] &&
      (live.passages[384]&15)==15 && (live.passages[385]&15)==0
    count=0
    EAST_CELLS.each do |x,y|
      next unless MapIDPaldeaConnections.free?(live,x,y)
      next unless [0,1,2].map{|z|raw.data[x,y,z]}==[384,0,0]
      raw.data[x,y,0]=385;count+=1
    end
    Paldea02.note("PALDEA_EAST_TOUCH_OPEN #{count}") if count>0
    true
  end
  module MapPatch
    def setup(*args,**kw,&b)
      r=super
      MapIDPaldeaTouch.open_east!(self)
      r
    end
  end
  module Cache
    def load_map(*a,**kw,&b)
      r=super
      $map_factory.maps.each{|m|MapIDPaldeaTouch.open_east!(m)} if $map_factory && $map_factory.respond_to?(:maps)
      r
    end
  end
  def self.install!
    return true if installed?
    f=MapIDPaldeaEventFixes
    return false unless f.installed? && MapIDPaldeaConnections.installed? && f.pins_match?
    @east_ready=EAST_PINS.all?{|path,sha| f.sha256_file(path)==sha}
    rows=f::ROWS.dup
    PaldeaIntegrated::GATES.each do |eid,r|
      mid,*coords=r
      key=[mid,eid].freeze
      rows[key]||=[*coords,:integrated,"Paldea: #{mid} > #{coords[4]}","PaldeaIntegrated.cross?(@event_id,get_character(0))",nil].freeze
    end
    PaldeaL5ExpansionQA::GATES.each do |r|
      mid,eid,*coords=r
      next unless [:dry,:surf].include?(r[12])
      key=[mid,eid].freeze
      next if PaldeaL5ExpansionQA::PORTAL_ART.key?(key)
      rows[key]||=[*coords[0,8],:l5,PaldeaL5ExpansionQA.gate_nm(mid,eid),"PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))",nil].freeze
    end
    f.send(:remove_const,:ROWS);f.const_set(:ROWS,rows.freeze)
    f.singleton_class.prepend(Expanded)
    PaldeaArtazonRoad.singleton_class.prepend(ArtazonGuard)
    Game_Player.prepend(Player)
    Game_Map.prepend(MapPatch)
    Game.singleton_class.prepend(Cache)
    @installed=true
    Paldea02.note("MAPID_PALDEA_TOUCH_READY rows=#{rows.size} pure=#{PURE.size} east=#{EAST_CELLS.size}")
    true
  rescue StandardError,ScriptError=>e
    Paldea02.fail_at("MAPID_PALDEA_TOUCH_REFUSED",e)
    false
  end
  module Boot
    def note(msg)
      r=super
      MapIDPaldeaTouch.install! if msg.to_s.start_with?("PALDEA_FASTBOOT_FINISH")
      r
    end
  end
  def self.install_boot!
    Paldea02.singleton_class.prepend(Boot) unless Paldea02.singleton_class.ancestors.include?(Boot)
  end
end
