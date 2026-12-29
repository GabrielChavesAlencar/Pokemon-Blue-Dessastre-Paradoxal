# encoding: UTF-8
module MapIDPaldeaSchoolNPCs
  OWNERS={
    [8063,2] => [14,16,"Paldea: Carmine at the Mossui Community Center [QA]","trainer_PALDEA_QA_CARMINE","PaldeaMossuiRuntime.on_carmine(@event_id,get_character(0))",:kit_carmine_first,nil].freeze,
    [8063,10] => [4,10,"Paldea: Carmine outside her Mossui home [QA]","trainer_PALDEA_QA_CARMINE","PaldeaKitakamiFestival.scene(@event_id,get_character(0),:carmine)",:kit_carmine_festival,nil].freeze,
    [8076,2] => [96,49,"Paldea: Kieran at the Dreaded Den approach [QA]","PaldeaQAKieran","PaldeaKitakamiDen.on_kieran(@event_id,get_character(0))",:kit_kieran_den,nil].freeze,
    [8076,8] => [94,50,"Paldea: Kieran's final trial at the Dreaded Den [QA]","PaldeaQAKieran","PaldeaKitakamiEnding.on_actor(@event_id,get_character(0),:kieran)",:kit_kieran_final,nil].freeze,
    [8034,5] => [102,13,"Paldea: Arven shares the Sour Herba Mystica [QA]","trainer_PALDEA_QA_ARVEN","PaldeaAsadoTitan.action(@event_id,get_character(0),:meal,102,14)",:arven_asado,nil].freeze,
    [8014,6] => [88,11,"Paldea: Arven shares the Sweet Herba Mystica [QA]","trainer_PALDEA_QA_ARVEN","PaldeaKlawfDen.meal(@event_id,get_character(0),88,12)",:arven_klawf,nil].freeze,
    [8000,6] => [61,16,"Paldea: Nemona first beach battle [QA]","NPC_SV_Nemona","PaldeaOpeningBeachBattle.on_interact(@event_id, get_character(0))",:nemona_beach,nil].freeze,
    [8028,2] => [25,62,"Paldea: Nemona catching tutorial [QA]","NPC_SV_Nemona","PaldeaOpeningCapture.on_interact(@event_id, get_character(0))",:nemona_capture,nil].freeze,
    [8028,7] => [35,20,"Paldea: Nemona at upper grotto ledge [QA]","NPC_SV_Nemona","PaldeaOpeningLedge.on_nemona(@event_id, get_character(0))",:nemona_ledge,nil].freeze,
    [8028,10] => [24,1,"Paldea: Nemona lighthouse lookout [QA]","NPC_SV_Nemona","PaldeaOpeningLighthouse.on_nemona(@event_id, get_character(0))",:nemona_lighthouse,nil].freeze,
    [8001,2] => [37,24,"Paldea: Nemona introduces the Los Platos Center [QA]","NPC_SV_Nemona","PaldeaOpeningLosPlatos.on_nemona(@event_id, get_character(0))",:nemona_center,nil].freeze,
    [8012,3] => [32,2,"Paldea: Nemona challenges at the Mesagoza gate [QA]","NPC_SV_Nemona","PaldeaOpeningMesagozaGate.on_nemona(@event_id, get_character(0))",:nemona_gate,nil].freeze,
    [8002,3] => [49,46,"Paldea: Nemona offers the Tera Orb [QA]","NPC_SV_Nemona","PaldeaOpeningStarField.on_actor(1, @event_id, get_character(0))",:nemona_orb,nil].freeze,
    [8031,2] => [20,12,"Paldea: Nemona welcomes you to the Academy [QA]","NPC_SV_Nemona","PaldeaOpeningAcademy.on_nemona(@event_id, get_character(0))",:nemona_welcome,nil].freeze,
    [8031,6] => [73,33,"Paldea: Nemona and La Primera in the staff room [QA]","NPC_SV_Nemona","PaldeaAcademyOrientation.on_room(:staff, @event_id, get_character(0))",:nemona_staff,nil].freeze,
    [8002,11] => [49,30,"Paldea: Nemona at the start of the Treasure Hunt [QA]","NPC_SV_Nemona","PaldeaTreasureHunt.on_scene(@event_id, get_character(0), :invitations)",:nemona_invite,nil].freeze,
    [8002,16] => [50,51,"Paldea: Nemona in Mesagoza final match [QA]","trainer_PALDEA_QA_LEAGUE_NEMONA","PaldeaVictoryRoad.action(@event_id,get_character(0),:nemona,50,52)",:nemona_final,nil].freeze,
    [8002,18] => [49,70,"Paldea: The Way Home arrival [QA]","NPC_SV_Nemona","PaldeaAreaZeroReturnScene.credits(@event_id,get_character(0))",:nemona_credits,nil].freeze,
    [8002,5] => [50,47,"Paldea: Penny before the Academy [QA]","PaldeaQAPenny","PaldeaOpeningStarField.on_penny(@event_id, get_character(0))",:penny_intro,nil].freeze,
    [8002,20] => [57,25,"Paldea: Starfall penny [QA]","PaldeaQAPenny","PaldeaStarfall.on_event(@event_id,get_character(0),:penny)",:penny_final,nil].freeze,
    [8002,21] => [47,40,"Paldea: Starfall thanks [QA]","PaldeaQAPenny","PaldeaStarfall.on_event(@event_id,get_character(0),:thanks)",:penny_thanks,nil].freeze,
    [8002,9] => [59,26,"Paldea: Clavell announces the Treasure Hunt [QA]","PaldeaQAClavell","PaldeaTreasureHunt.on_scene(@event_id, get_character(0), :announcement)",:clavell_announcement,nil].freeze,
    [8031,10] => [16,37,"Paldea: professor briefing in Clavell office [QA]","PaldeaQAClavell","PaldeaAcademyOrientation.on_room(:director, @event_id, get_character(0))",:clavell_director,nil].freeze,
    [8002,19] => [47,26,"Paldea: Starfall clavell [QA]","PaldeaQAClavell","PaldeaStarfall.on_event(@event_id,get_character(0),:clavell)",:clavell_final,"BluePaldeaAuthor_ClavellScarlet"].freeze,
    [8031,15] => [17,37,"Paldea: Starfall office [QA]","PaldeaQAClavell","PaldeaStarfall.on_event(@event_id,get_character(0),:office)",:clavell_office,"BluePaldeaAuthor_ClavellScarlet"].freeze,
    [8028,9] => [25,9,"Paldea: Arven at lighthouse facade [QA]","trainer_PALDEA_QA_ARVEN","PaldeaOpeningLighthouse.on_arven(@event_id, get_character(0))",:arven_intro,nil].freeze,
    [8031,8] => [86,13,"Paldea: Arven and Cassiopeia in the cafeteria [QA]","trainer_PALDEA_QA_ARVEN","PaldeaAcademyOrientation.on_room(:cafeteria, @event_id, get_character(0))",:arven_cafeteria,nil].freeze,
    [8002,12] => [51,30,"Paldea: Arven at the start of the Treasure Hunt [QA]","trainer_PALDEA_QA_ARVEN","PaldeaTreasureHunt.on_scene(@event_id, get_character(0), :invitations)",:arven_invite,nil].freeze,
    [8018,6] => [129,13,"Paldea: Legends sky meal [QA]","trainer_PALDEA_QA_ARVEN","PaldeaLegendsTrail.action(:sky,:meal,@event_id,get_character(0))",:arven_sky,nil].freeze,
    [8023,8] => [125,13,"Paldea: Legends steel meal [QA]","trainer_PALDEA_QA_ARVEN","PaldeaLegendsTrail.action(:steel,:meal,@event_id,get_character(0))",:arven_steel,nil].freeze,
    [8036,6] => [101,13,"Paldea: Legends dragon meal [QA]","trainer_PALDEA_QA_ARVEN","PaldeaLegendsTrail.action(:dragon,:meal,@event_id,get_character(0))",:arven_dragon,nil].freeze,
    [8028,15] => [22,12,"Paldea: Legends story duel [QA]","trainer_PALDEA_QA_ARVEN","PaldeaLegendsTrail.action(:story,:duel,@event_id,get_character(0))",:arven_duel,nil].freeze,
    [8030,2] => [13,17,"Paldea: Legends story lab [QA]","trainer_PALDEA_QA_ARVEN","PaldeaLegendsTrail.action(:story,:lab,@event_id,get_character(0))",:arven_lab,nil].freeze,
    [8031,4] => [65,11,"Paldea: Jacq first homeroom [QA]","PaldeaQAJacq","PaldeaAcademyOrientation.on_room(:homeroom, @event_id, get_character(0))",:jacq,"NPC_XY_Scientist_Man"].freeze,
    [8031,14] => [18,12,"Paldea: Briar at the Academy [QA]","PaldeaQABriar","PaldeaMossuiStudy.school_trip?(@event_id,get_character(0))",:briar,"NPC_XY_Scientist_Woman"].freeze,
    [8031,16] => [19,13,"Paldea: Cyrano at the Academy [QA]","PaldeaQACyrano","PaldeaBlueberryOpening.invite?(@event_id,get_character(0))",:cyrano,"NPC_SWSH_Gentleman"].freeze,
    [8033,13] => [50,7,"Paldea: Top Champion Geeta [QA]","trainer_PALDEA_QA_LEAGUE_GEETA","PaldeaVictoryRoad.action(@event_id,get_character(0),:geeta,50,8)",:geeta,nil].freeze,

  }.freeze
  ART={
    "BluePaldeaAuthor_ClavellScarlet"=>["3c44bdba939120db4b97791ee04dbaa057645c1a1c36b82fee87651aabd2df2d",[256,256].freeze].freeze,
    "NPC_XY_Scientist_Man"=>["0e298604f7bda8a5bfea9f2dc718dee7cb99dc267d699fdd7b9fa969d860327a",[256,256].freeze].freeze,
    "NPC_XY_Scientist_Woman"=>["8148ff47c6a9699631d7c07577aa5de8582e3f5404c61dffda72337698f347ef",[256,256].freeze].freeze,
    "NPC_SWSH_Gentleman"=>["71c3cd6a9ad3290c00db07675a5d9917fac017d9b296cc48ab64f801ae36217b",[256,256].freeze].freeze,
  }.freeze
  SOURCES={
    "Data/blue-paldea-kitakami-android/MapIDKitakamiIntro.rb.DISABLED"=>"bd8f1528c5abb677c2339dec104e25166b65a4c77bc42e9ed06f35d4f99b1b69",
    "Data/blue-paldea-kitakami-android/MapIDKitakamiFestival.rb.DISABLED"=>"dadcacda4853f40bee61356ea9ca90d3aa6eeff10c2be2d326e17c204650762b",
    "Data/blue-paldea-kitakami-android/MapIDKitakamiSigns.rb.DISABLED"=>"fa974fd7ab8a146047ad618c414d3f9fb64e1850108ada9e5cb24300fcf9df27",
    "Data/blue-paldea-kitakami-android/MapIDKitakamiThirdCrystal.rb.DISABLED"=>"5ddadecd64d715f6a790739917bd695ad9eb88afe8a2a7038d9b9418898f79f0",
    "Data/blue-paldea-kitakami-android/MapIDKitakamiFinale.rb.DISABLED"=>"62378d85906733131a914379e30bd80f7518f4cc71c6e75a4a8f190e76377979",
    "Data/blue-paldea-kitakami-android/Event8076-8.rxdata"=>"9a66caab12f5c86d240d1c904e201253356193f8aae46276d27a892aef3768f2",
    "Data/blue-paldea-campaign-android/Map8063.rxdata"=>"46a8dedb21fff9e6c05f368a4549ffddafd43067ae34524ed55dbd7290c63427",
    "Data/blue-paldea-campaign-android/Map8076.rxdata"=>"e8bf24b074e52225c1a468481217498317e64fe77b5b5a473cd9a35c7d260de1",
    "Data/blue-paldea-opening/Story.rb"=>"3ef58d2e35052f84f60412bf0049b9903c16038fcf53ef588b1ca23780e1ce95",
    "Data/blue-paldea-integrated-qa/League.rb"=>"43884f66f76627dc6e1665462a53a3bbbb562cb30abfc6410fa1f184cbd496cb",
    "Data/blue-paldea-integrated-qa/Zero.rb"=>"fc9810052ba3cb81488c1ce3d40952be8ea9c3d0049e97212fddaa14172f8cb2",
    "Data/blue-paldea-integrated-qa/MapIDStarSegin.rb"=>"08720bd113847be0b4cd421fcb52dda20ecd5334fe5f1dfc011675195f621522",
    "Data/blue-paldea-opening/MapIDLegends.rb"=>"6bc499e3393f2fe40f40c199ce1098eba957c69059a51a3c320c3d6803cb187e",
  }.freeze
  # Read the immutable story owner facts only. A malformed/unexpected save does
  # not mutate inventory, page switches or progression and retains native event.
  def self.rows(g); PaldeaOpeningStarter.current_state(g); end
  def self.orientation?(g,phase)
    PaldeaAcademyOrientation.eligible?(g,phase) && PaldeaAcademyOrientation.current(g)[phase]!=true
  end
  def self.nemona(g)
    return nil unless g
    r=rows(g)
    h=PaldeaTreasureHunt
    s=PaldeaOpeningTeamStar
    gate=PaldeaOpeningMesagozaGate
    if h.briefed?(g)
      f=PaldeaAreaZeroFinale
      return :nemona_credits if PaldeaAreaZeroReturn.pending_home?(g,f.opening_edition(g))
      return :nemona_final if PaldeaVictoryRoad.stage(g)==6 && r[PaldeaVictoryRoad::FINAL]!=true
      # A pending bag-full prize remains claimable whenever Nemona has
      # no active higher-priority story appointment.
      return :nemona_gate if r[gate::RESULT]=="win" && r[gate::GIFT]!=true
      return nil
    end
    return :nemona_invite if h.announced?(g)
    if PaldeaOpeningAcademy.welcomed?(g)
      return :nemona_staff if orientation?(g,:staff)
      return nil
    end
    return :nemona_welcome if s.finished?(g)
    if gate.ready?(g)
      phase=r.fetch(s::STEP,0)
      return :nemona_orb if phase==0 || phase==1
      return nil
    end
    return :nemona_gate if gate.eligible?(g)
    return :nemona_center if PaldeaOpeningLosPlatos.ready?(g)
    return :nemona_lighthouse if PaldeaOpeningArven.finished?(g)
    return :nemona_ledge if PaldeaOpeningGrotto.rescued?(g) && !PaldeaOpeningLedge.complete?(g)
    return :nemona_capture if PaldeaOpeningFarewell.finished?(g) && !PaldeaOpeningCapture.finished?(g)
    return :nemona_beach if PaldeaOpeningStarter::Fact.fact_species(r) && r["nemona_beach_dex"]!=true
    nil
  end
  def self.visible_role?(role,g)
    return true if [:briar,:cyrano].include?(role) # preserve invitation/repeat travel handlers
    return false unless g
    return nemona(g)==role if role.to_s.start_with?("nemona_")
    r=rows(g)
    h=PaldeaTreasureHunt
    s=PaldeaOpeningTeamStar
    case role
    when :penny_intro then s::G.ready?(g) && !s.finished?(g)
    when :penny_final then PaldeaStarfall.visible?(:penny,nil,g)
    when :penny_thanks then PaldeaStarfall.visible?(:thanks,nil,g)
    when :clavell_announcement then PaldeaAcademyOrientation.rested?(g) && !h.announced?(g)
    when :clavell_director then orientation?(g,:director)
    when :clavell_final then PaldeaStarfall.visible?(:clavell,nil,g)
    when :clavell_office then PaldeaStarfall.visible?(:office,nil,g)
    when :arven_intro then PaldeaOpeningLedge.complete?(g) && !PaldeaOpeningArven.finished?(g)
    when :arven_cafeteria then orientation?(g,:cafeteria)
    when :arven_invite then h.announced?(g) && !h.briefed?(g)
    when :arven_klawf then h.briefed?(g) && PaldeaKlawfTrial.herba_access?(g) && !PaldeaKlawfTrial.dash_unlocked?(g)
    when :arven_asado then h.briefed?(g) && PaldeaAsadoTitan.stage(g)==:herba_room
    when :arven_sky,:arven_steel,:arven_dragon
      PaldeaLegendsTrail.active_step?(g,role.to_s.sub("arven_","").to_sym,:meal)
    when :arven_duel then PaldeaLegendsTrail.ready?(g) && PaldeaLegendsTrail.active_step?(g,:story,:duel)
    when :arven_lab then PaldeaLegendsTrail.ready?(g) && PaldeaLegendsTrail.active_step?(g,:story,:lab)
    when :jacq then PaldeaOpeningAcademy.welcomed?(g)
    # Two same-map DLC duplicates with exact owner and native phase evidence.
    # Briar/Cyrano and the reused Kieran sign-hint actors are not altered.
    when :kit_carmine_first
      PaldeaMossuiOpening.eligible?(g) && !PaldeaMossuiOpening.outcome(g)
    when :kit_carmine_festival
      PaldeaKitakamiFestival.ready?(g,$bag) && PaldeaKitakamiFestival.phase(g)==:prepared &&
        $bag.has?(PaldeaKitakamiFestival::STYLE)
    when :kit_kieran_den
      PaldeaKitakamiDen.ready?(g,$bag) && r[PaldeaKitakamiDen::WIN]!=true
    when :kit_kieran_final
      PaldeaKitakamiEnding.ready?(g,$bag) && PaldeaKitakamiEnding.state(g)[:step]==:apology
    when :geeta then true # keep native League and rematch owner
    else true
    end
  end
  def self.bound(ev)
    return nil unless ev.respond_to?(:map_id) && ev.respond_to?(:id)
    r=OWNERS[[ev.map_id,ev.id]]
    return nil unless r && ev.name==r[2] && [ev.x,ev.y]==r[0,2]
    raw=ev.instance_variable_get(:@event)
    p=ev.instance_variable_get(:@page)
    return nil unless raw && raw.name==r[2] && raw.id==ev.id && [raw.x,raw.y]==r[0,2]
    return nil unless p && raw.pages.include?(p) && p.graphic.character_name==r[3] &&
      p.trigger==0 && p.list.equal?(ev.list) &&
      p.list.any?{|c| [111,355,655].include?(c.code) && c.parameters.include?(r[4])}
    r
  end
  def self.hidden?(ev,r=nil)
    r ||= bound(ev)
    return false unless r
    # Multiple Titan meal objectives can coexist in the open world. Arven
    # appears only in the area currently visited; each independent scene remains
    # accessible as soon as the player enters its own map.
    if [:arven_klawf,:arven_asado,:arven_sky,:arven_steel,:arven_dragon].include?(r[5]) &&
        $game_map && $game_map.map_id!=ev.map_id
      return true
    end
    !visible_role?(r[5],$PokemonGlobal)
  rescue StandardError,ScriptError
    false
  end
  def self.art(ev,row,base)
    name=row[6]
    return base unless name && base==row[3] && @verified && @verified[name]
    if name=="BluePaldeaAuthor_ClavellScarlet"
      return base unless PaldeaOpeningAcademy.edition($PokemonGlobal)=="Naranja"
    end
    name
  end
  module EventPresence
    # Getter-based projection handles live phase changes and cached Continue
    # maps without touching serialized @page, @through or @character_name.
    def character_name
      base=super
      row=MapIDPaldeaSchoolNPCs.bound(self)
      return base unless row
      return "" if MapIDPaldeaSchoolNPCs.hidden?(self,row)
      # The existing Starfall module masks the live graphic on refresh.
      # When the phase has advanced, restore only this exact bound native page.
      if base.empty? && @paldea_starfall_masked && [:clavell_final,:clavell_office,:penny_final,:penny_thanks].include?(row[5])
        base=row[3]
      end
      MapIDPaldeaSchoolNPCs.art(self,row,base)
    end
    def through
      return true if MapIDPaldeaSchoolNPCs.hidden?(self)
      super
    end
    def start(*args,&block)
      return nil if MapIDPaldeaSchoolNPCs.hidden?(self)
      super
    end
  end
  def self.sha(path)
    return nil unless File.file?(path)
    if defined?(Digest::SHA256)
      begin
        return Digest::SHA256.file(path).hexdigest.downcase
      rescue StandardError,ScriptError,NotImplementedError
      end
    end
    if defined?(BlueMapIDKalosStartSeal)
      return BlueMapIDKalosStartSeal.crypto.sha256(File.binread(path)).downcase
    end
    nil
  rescue StandardError,ScriptError
    nil
  end
  def self.install!
    return true if @ready
    return false unless defined?(Game_Event) && defined?(PaldeaTreasureHunt) && defined?(PaldeaVictoryRoad) &&
      defined?(PaldeaAreaZeroReturn) && defined?(PaldeaStarfall) && defined?(PaldeaLegendsTrail)
    return false unless defined?(PaldeaMossuiOpening) && defined?(PaldeaKitakamiFestival) && defined?(PaldeaKitakamiEnding)
    return false unless SOURCES.all?{|p,pin|sha(p)==pin}
    @verified=ART.to_h{|name,(pin,dims)|
      p="Graphics/Characters/#{name}.png"
      good=File.file?(p) && File.binread(p,24).byteslice(16,8).unpack("NN")==dims && sha(p)==pin
      [name,good]}
    return false unless @verified.values.all?
    Game_Event.prepend(EventPresence) unless Game_Event.ancestors.include?(EventPresence)
    @ready=true
    Paldea02.note("MAPID_PALDEA_SCHOOL_NPCS_READY owners=#{OWNERS.length} assets=#{ART.length}") if defined?(Paldea02)
    true
  rescue StandardError,ScriptError=>e
    Paldea02.fail_at("MAPID_PALDEA_SCHOOL_NPCS_BIND",e) if defined?(Paldea02)
    false
  end
  def self.ready?; @ready==true; end
  module Boot
    def note(message,*args,&block)
      result=super
      MapIDPaldeaSchoolNPCs.install! if message.to_s.start_with?("PALDEA_FASTBOOT_FINISH")
      result
    end
  end
  def self.install_boot!
    # Production always arms the deferred fully loaded boundary. Native warm QA calls install! directly.
    return false unless defined?(Paldea02)
    Paldea02.singleton_class.prepend(Boot) unless Paldea02.singleton_class.ancestors.include?(Boot)
    true
  end
end
