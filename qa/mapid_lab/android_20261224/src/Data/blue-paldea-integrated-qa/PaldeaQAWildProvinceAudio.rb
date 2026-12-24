# Candidate only; explicit bind! required. No trainer, victory or field hooks.
module PaldeaQAWildProvinceAudio
  PINS={
    "Blue_Paldea_SV_010"=>"47977b3656d59e7d0956fd0db6cbf9497a577f2c73ec4b82a8bbb88f4e53123d",
    "Blue_Paldea_SV_021"=>"a276a9e5df292313d38422797462ef827b827101e705c8e325bc380629ffb6ec",
    "Blue_Paldea_Asado_Wild"=>"aef74dae4a3d115809a5e9575f5f4576795c02bc0cf9c5d3fd9e090d38504d15",
    "Blue_Paldea_East_Wild"=>"39132f57e2f6cdb9053c4ba0fdd75a124d202f2dcc9f6d8dd21971a7d04fb354",
    "Blue_Paldea_North_Wild"=>"7a7d7ac1c4a8552c1d51a5178514e35a207e853932289b1a35e711622f1ed9a8"
  }.freeze
  TRACK={}
  [8000,8028].each{|id| TRACK[id]="Blue_Paldea_SV_010"}
  ([8012,8013,8014,8015,8016,8017]+[8092,8093,8094,8096,8097,8120]).each{|id| TRACK[id]="Blue_Paldea_SV_021"}
  [8018,8019,8020,8034,8102,8115,8134].each{|id| TRACK[id]="Blue_Paldea_Asado_Wild"}
  [8001,8002,8003,8010].each{|id|TRACK[id]="Blue_Paldea_SV_021"}
  [8005,8021,8022,8023,8038,8103,8104,8105,8140,8141].each{|id|TRACK[id]="Blue_Paldea_East_Wild"}
  [8006,8007].each{|id|TRACK[id]="Blue_Paldea_Asado_Wild"}
  [8011,8024,8025,8026,8036,8039,8040,8110,8112,8113,8114,8117,8118,8135].each{|id|TRACK[id]="Blue_Paldea_North_Wild"}
  TRACK.freeze
  MIXED={
    8004=>{"South Province (Area Three)"=>"Blue_Paldea_SV_021","East Province (Area One)"=>"Blue_Paldea_East_Wild"}.freeze,
    8008=>{"Dalizapa Passage"=>"Blue_Paldea_North_Wild","East Province (Area Three)"=>"Blue_Paldea_East_Wild"}.freeze,
    8009=>{"Dalizapa Passage"=>"Blue_Paldea_North_Wild","West Province (Area Three)"=>"Blue_Paldea_Asado_Wild"}.freeze
  }.freeze
  def self.mixed_track(id)
    row=MIXED[id]
    return nil unless row && $game_player &&
      defined?(PaldeaWildUrbanOutskirtsQA) && defined?(PaldeaWildUrbanWideQA)
    xy=[$game_player.x,$game_player.y]
    legacy=PaldeaWildUrbanOutskirtsQA::DATA[id]
    wide=PaldeaWildUrbanWideQA::DATA[id]
    return nil unless legacy && wide
    names=[]
    legacy[:regions].each{|r|names << r[:name] if r[:cells].include?(xy)}
    wide["groups"].each{|g|names << g["ref_name"] if g["ground"].include?(xy) || g["open"].include?(xy)}
    names.uniq!
    names.size==1 ? row[names.first] : nil
  rescue StandardError,ScriptError
    nil
  end
  def self.bind!(crypto,approved_copy:false)
    return false unless approved_copy.equal?(true) && BlueKalosAndroidBoot.owned?
    return false unless defined?(PokemonEncounters) && PokemonEncounters.method_defined?(:choose_wild_pokemon)
    return true if @ready && Object.ancestors.include?(BattleAudio) && PokemonEncounters.ancestors.include?(RollWitness)
    PINS.each do |name,sha|
      bytes=PaldeaAndroidDisposableProfile.verify!("Audio/BGM/#{name}.ogg",sha,crypto,35_000_000)
      return false unless bytes.start_with?("OggS")
    end
    PokemonEncounters.prepend(RollWitness) unless PokemonEncounters.ancestors.include?(RollWitness)
    Object.prepend(BattleAudio) unless Object.ancestors.include?(BattleAudio)
    @ready=true
    # The independent identity guard is loaded after audio's exact roll witness.
    # A refusal is explicit; previously verified provincial audio still works.
    begin
      identity_path="Data/blue-paldea-integrated-qa/PaldeaAuthoredWildIdentityQA.rb"
      PaldeaAndroidDisposableProfile.verify!(identity_path,"58b5ecb662f5011f8b58b0e13cb41a87353a3956ea1e210230e74347a6787fbc",crypto,64000)
      load identity_path
      raise "authored wild identity not bound" unless PaldeaAuthoredWildIdentityQA.bind!(crypto,approved_copy:true)
      Paldea02.note("PALDEA_AUTHORED_WILD_IDENTITY_QA_BOUND")
    rescue StandardError,ScriptError=>e
      begin
        Paldea02.fail_at("PALDEA_AUTHORED_WILD_IDENTITY_QA_BIND_REFUSED",e)
      rescue StandardError,ScriptError
      end
    end
    true
  end
  def self.approved?(id)
    (defined?(PaldeaIntegrated) && PaldeaIntegrated.approved?(id)) ||
      (defined?(BluePocoPaldeaNative) && BluePocoPaldeaNative.active?(id)) ||
      (defined?(PaldeaL5ExpansionQA) && PaldeaL5ExpansionQA.active?(id))
  end
  def self.natural?(party)
    return false unless party.is_a?(Array) && !party.empty? &&
      defined?(Pokemon) && party.all?{|p|p.is_a?(Pokemon)}
    t=Thread.current[STEP_KEY]
    e=natural_entry
    return false unless live_step?(t,e)
    party.all?{|mon|t[:foes].any?{|p|p.equal?(mon)}}
  end
  STEP_KEY=:paldea_qa_province_wild_step
  def self.natural_entry
    return nil unless $game_temp && $game_map && $game_player
    entry=PaldeaWildNaturalRoutesPilotQA.current_entry if defined?(PaldeaWildNaturalRoutesPilotQA) &&
      PaldeaWildNaturalRoutesPilotQA.respond_to?(:current_entry)
    kind=:pilot
    unless entry
      return nil unless defined?(MapIDPaldeaFieldEncounter) && MapIDPaldeaFieldEncounter.respond_to?(:live?) &&
        MapIDPaldeaFieldEncounter.live? && defined?(BluePaldeaHabitat)
      entry=BluePaldeaHabitat.here
      kind=:legacy
    end
    [kind,entry] if entry.is_a?(Array) && entry.length==3 && entry[2].is_a?(Array) &&
      entry[0]==$game_temp.encounter_type
  rescue StandardError,ScriptError
    nil
  end
  def self.same_entry?(a,b)
    a && b && a[0]==b[0] && (a[0]==:pilot ? a[1].equal?(b[1]) : a[1]==b[1])
  end
  def self.live_step?(t,e)
    !!(t && e && $game_player && t[:map].equal?($game_map) && t[:temp].equal?($game_temp) &&
      t[:hero].equal?($game_player) && t[:global].equal?($PokemonGlobal) &&
      t[:xy]==[$game_player.x,$game_player.y] && same_entry?(t[:entry],e))
  end
  # The native EvolutionScaling wrapper transforms the rolled pair before
  # returning from choose_wild_pokemon. Witness this exact returned pair once.
  def self.capture_roll(enc,t,e,kind,result)
    return unless t && t.equal?(Thread.current[STEP_KEY]) && e && enc.equal?($PokemonEncounters) &&
      result.is_a?(Array) && result.length>=2 && result[0].is_a?(Symbol) && result[1].is_a?(Integer) &&
      result[1].between?(1,100) && kind==e[1][0] &&
      !($game_temp.respond_to?(:in_battle) && $game_temp.in_battle)
    now=natural_entry
    return unless same_entry?(e,now)
    t[:entry] ||= e
    return unless live_step?(t,now)
    t[:rolled] << [result[0],result[1]].freeze
  rescue StandardError,ScriptError
    nil
  end
  module RollWitness
    def choose_wild_pokemon(kind,chance_rolls=1,*args,**kw,&block)
      t=Thread.current[PaldeaQAWildProvinceAudio::STEP_KEY]
      e=PaldeaQAWildProvinceAudio.natural_entry if t
      result=super
      PaldeaQAWildProvinceAudio.capture_roll(self,t,e,kind,result)
      result
    end
  end

  def self.cave_8101_track
    return nil unless $game_map && $game_map.map_id==8101 &&
      [$game_map.width,$game_map.height]==[60,40] &&
      defined?(PaldeaL5ExpansionQA) && PaldeaL5ExpansionQA.active?(8101) &&
      defined?(PaldeaWildAnnexWideQA) && PaldeaWildAnnexWideQA.ready? && PaldeaWildAnnexWideQA.owned?
    row=PaldeaWildAnnexWideQA::DATA[8101]
    return nil unless row && row["shape"]==[60,40] && row["role"]==619 &&
      row["name"]=="PaldeaL5New8101" && row["method"]=="Cave" &&
      row["gates"]==[[8040,9872,68,41,68,42,8101,53,34,8,false,"treasure_hunt","dry"],[8101,1,53,35,53,34,8040,68,42,2,true,"none","dry"]] &&
      PaldeaWildAnnexWideQA.exact_gates?(8101,row)
    e=natural_entry
    e && e[0]==:pilot && e[1][0]==:Cave ? "Blue_Paldea_North_Wild" : nil
  end
  def self.cue(party)
    return nil unless @ready && BlueKalosAndroidBoot.owned? && $game_map && $PokemonGlobal &&
      !$PokemonGlobal.nextBattleBGM && !$PokemonGlobal.partner &&
      !Thread.current[:paldea_titan_local] && !Thread.current[:paldea_zero_target] &&
      !(defined?(PaldeaQATitanAudio) && PaldeaQATitanAudio.respond_to?(:scope) && PaldeaQATitanAudio.scope)
    id=$game_map.map_id
    return nil unless approved?(id) && natural?(party)
    name=id==8101 ? cave_8101_track : (TRACK[id] || mixed_track(id))
    PINS.key?(name) ? name : nil
  rescue StandardError,ScriptError
    nil
  end
  module BattleAudio
    private
    def pbBattleOnStepTaken(repel_active,*args,**kw,&block)
      key=PaldeaQAWildProvinceAudio::STEP_KEY
      prior=Thread.current[key]
      Thread.current[key]={map:$game_map,temp:$game_temp,hero:$game_player,global:$PokemonGlobal,xy:($game_player ? [$game_player.x,$game_player.y] : nil),entry:nil,rolled:[],foes:[]}
      super
    ensure
      Thread.current[key]=prior
    end
    def pbGenerateWildPokemon(species,level,isRoamer=false,*args,**kw,&block)
      t=Thread.current[PaldeaQAWildProvinceAudio::STEP_KEY]
      t[:rolled].clear if isRoamer && t
      e=PaldeaQAWildProvinceAudio.natural_entry unless isRoamer
      i=t[:rolled].index([species,level]) if !isRoamer && t && PaldeaQAWildProvinceAudio.live_step?(t,e)
      valid=!i.nil?
      t[:rolled].delete_at(i) if valid
      mon=super
      if !isRoamer && valid && t && defined?(Pokemon) && mon.is_a?(Pokemon) &&
          t.equal?(Thread.current[PaldeaQAWildProvinceAudio::STEP_KEY]) &&
          PaldeaQAWildProvinceAudio.live_step?(t,PaldeaQAWildProvinceAudio.natural_entry) &&
          PaldeaQAWildProvinceAudio.same_entry?(e,t[:entry])
        t[:foes]<<mon
      end
      mon
    end
    def pbGetWildBattleBGM(party,*args,**kw)
      name=PaldeaQAWildProvinceAudio.cue(party)
      return super unless name
      begin
        Paldea02.note("PALDEA_WILD_PROVINCE_BGM map=#{$game_map.map_id} #{name}")
      rescue StandardError,ScriptError
      end
      pbStringToAudioFile(name) || super
    end
  end
end
