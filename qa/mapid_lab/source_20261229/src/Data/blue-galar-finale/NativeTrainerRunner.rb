# encoding: UTF-8
# INACTIVE. Engine adapter for actual TrainerBattle.start_core results ONLY.
# No automatic registration; install after room hashes, type bindings, MapID
# guard and all catalog checks are approved. Wild/raid scene adapters still
# require the native engine-specific callbacks declared in HANDOFF.md.
require_relative "MapIDGalarFinale"
module MapIDGalarFinale
  class NativeTrainerRunner
    TYPE_FALLBACK={
      "Marnie"=>%i[GALARIAN_SWSH_MARNIE GALARIAN_SWSH_BEAUTY],
      "Hop"=>%i[GALARIAN_SWSH_HOP GALARIAN_SWSH_YOUNGSTER],
      "Bea"=>%i[GALARIAN_SWSH_BEA GALARIAN_SWSH_DANCER],
      "Allister"=>%i[GALARIAN_SWSH_ALLISTER GALARIAN_SWSH_YOUNGSTER],
      "Bede"=>%i[GALARIAN_SWSH_BEDE GALARIAN_SWSH_YOUNGSTER],
      "Raihan"=>%i[GALARIAN_SWSH_RAIHAN GALARIAN_SWSH_LEAGUESTAFF_MAN],
      "Leon"=>%i[GALARIAN_SWSH_LEON GALARIAN_SWSH_LEAGUESTAFF_MAN],
      "Nessa"=>%i[GALARIAN_SWSH_NESSA GALARIAN_SWSH_BEAUTY],
      "Rose"=>%i[GALARIAN_SWSH_ROSE GALARIAN_SWSH_LEAGUESTAFF_MAN],
      "Oleana"=>%i[GALARIAN_SWSH_OLEANA GALARIAN_SWSH_BEAUTY],
      "Sordward"=>%i[GALARIAN_SWSH_SORDWARD GALARIAN_SWSH_LEAGUESTAFF_MAN],
      "Shielbert"=>%i[GALARIAN_SWSH_SHIELBERT GALARIAN_SWSH_LEAGUESTAFF_MAN],
      "Jane"=>%i[GALARIAN_SWSH_OFFICE_WORKER_WOMAN GALARIAN_SWSH_BEAUTY],
      "Carla"=>%i[GALARIAN_SWSH_OFFICE_WORKER_WOMAN GALARIAN_SWSH_BEAUTY],
      "Adalyn"=>%i[GALARIAN_SWSH_OFFICE_WORKER_WOMAN GALARIAN_SWSH_BEAUTY]
    }.freeze
    DEFAULT_TYPES=%i[GALARIAN_SWSH_OFFICE_WORKER_MAN GALARIAN_SWSH_LEAGUESTAFF_MAN].freeze
    CUP_NAMES=%w[Marnie Hop Bede Nessa Bea Allister Raihan Leon].freeze
    MACRO_ACE={"Oleana"=>:GARBODOR,"Rose"=>:COPPERAJAH}.freeze
    attr_reader :fallbacks
    def self.scope;@scope;end
    def self.scope=(s);@scope=s;end
    def initialize(catalog,version_base:140,type_map:{},role_maps:{})
      @catalog=catalog;@version_base=version_base;@types=type_map;@maps=role_maps;@rows={};@fallbacks=[]
      @bound=false
    end
    def candidate_type(name)
      return @types[name] if @types[name] && GameData::TrainerType.exists?(@types[name])
      Array(TYPE_FALLBACK[name]||DEFAULT_TYPES).find{|id|GameData::TrainerType.exists?(id)}
    end
    def species_id(row)
      id=row.fetch("species").to_sym
      return id unless row.key?("form")
      data=GameData::Species.get_species_form(id,row["form"])
      raise "Missing species form #{id}/#{row["form"]}" unless data && data.species==id && data.form==row["form"]
      data.id
    end
    def preflight
      errors=[];plans={}
      @catalog.fetch("trainers").sort.each_with_index do |(key,row),index|
        name=row["name"];type=candidate_type(name);ver=@version_base+index
        unless type
          errors<<["trainer_type",key,name];next
        end
        errors<<["trainer_id_collision",key,[type,name,ver]] if GameData::Trainer.exists?(type,name,ver)
        members=[]
        row["team"].each do |pk|
          begin
            id=species_id(pk)
            raise "species absent #{id}" unless GameData::Species.exists?(id)
            pk["moves"].each{|m|raise "move absent #{m}" unless GameData::Move.exists?(m.to_sym)}
            raise "item absent #{pk["item"]}" if pk["item"] && !GameData::Item.exists?(pk["item"].to_sym)
            raise "ability absent #{pk["ability"]}" if pk["ability"] && !GameData::Ability.exists?(pk["ability"].to_sym)
            sd=GameData::Species.get(id)
            members<<{species:sd.species,form:sd.form,level:pk["level"]}
          rescue StandardError=>e
            errors<<["roster",key,e.message]
          end
        end
        plans[key]={id:[type,name,ver],type:type,name:name,version:ver,members:members,catalog:row}
      end
      [plans,errors]
    end
    def bind!
      return true if @bound
      raise "Galar Dynamax prerequisite" unless defined?(MapIDGalarDynamax) && MapIDGalarDynamax.ready?
      plans,errors=preflight
      raise "finale roster preflight refused #{errors.inspect}" unless errors.empty?
      arena=@maps[:wyndon_arena]
      raise "Wyndon arena metadata missing" unless arena && MapIDGalarDynamax.mark_venue(arena,:cup)
      # Macro buildings are scoped per-authenticated encounter. They receive a
      # Power Spot only on the two specific signed rooms, not the elevator or city.
      [:rose_roof,:plant_platform].each do |role|
        id=@maps[role];m=id && GameData::MapMetadata.try_get(id)
        raise "Missing #{role} metadata" unless m && m.flags.is_a?(Array)
        m.flags.push("PowerSpot").uniq!
      end
      plans.each do |key,row|
        GameData::Trainer.register(id:row[:id],trainer_type:row[:type],real_name:row[:name],version:row[:version],pokemon:row[:members])
        @rows[key]=row
        @fallbacks<<[key,row[:name],row[:type].to_s] if !@types.key?(row[:name])
      end
      Battle.prepend(Witness) unless Battle.ancestors.include?(Witness)
      MapIDGalarDynamax.singleton_class.prepend(MacroVenue) unless MapIDGalarDynamax.singleton_class.ancestors.include?(MacroVenue)
      @bound=true
    end
    def foe(key)
      row=@rows.fetch(key); t=GameData::Trainer.get(row[:type],row[:name],row[:version]).to_trainer
      # Same effective-level rule as G1-G4, original levels remain in catalog.
      level=BlueCampaign.wild_level($player.party)
      raise "missing campaign scale" unless level.is_a?(Integer) && level.between?(1,100)
      t.party.zip(row[:catalog]["team"]).each do |pk,spec|
        sd=GameData::Species.get(species_id(spec))
        pk.species=sd.species if pk.species!=sd.species
        pk.form_simple=sd.form
        pk.forced_form=sd.form if sd.form>0 && MultipleForms.hasFunction?(sd.species,"getForm")
        raise "trainer form mismatch #{sd.id}" unless pk.form_simple==sd.form && pk.species_data.id==sd.id && pk.species_data.types==sd.types
        pk.level=level
        pk.moves=spec["moves"].map{|m|Pokemon::Move.new(m.to_sym)}
        pk.item=spec["item"].to_sym if spec["item"]
        pk.ability=spec["ability"].to_sym if spec["ability"] && pk.respond_to?(:ability=)
        if spec["gmax"]
          raise "Gmax variant absent #{pk.species}" unless pk.hasGigantamaxForm?
          pk.gmax_factor=true
        end
        pk.calc_stats;pk.heal
      end
      t
    end
    def music_for(key)
      music=@catalog["music"]
      choices=case key
      when "marnie_semi" then music["marnie_semi"]
      when /^hop_/ then music["hop_semi"]
      when "oleana" then music["oleana"]
      when "rose" then music["rose"]
      when /^leon_/ then music["leon"]
      when /^brother_/ then music["brothers"]
      when /^lift_|^eric|^elijah/ then music["macro"]
      else music["cup"]
      end
      (Array(choices)+["SwSh 024 Battle! (Trainer).ogg"]).find{|name|File.file?(File.join("Audio","BGM",name))}&.sub(/\.ogg\z/,"")
    end
    def victory_for(key)
      choices=key.start_with?("leon_") ? @catalog["music"]["leon_victory"] :
        (key.include?("_cup") || key.start_with?("marnie_semi","hop_semi") ? @catalog["music"]["cup_victory"] : [])
      (Array(choices)+["SwSh 025 Victory! (Trainer).ogg"]).find{|n|File.file?(File.join("Audio","BGM",n))}&.sub(/\.ogg\z/,"")
    end
    def start(key,role,data,token,host)
      return nil unless @bound && host.region_key=="GALAR" && $game_map.map_id==@maps[role] &&
        $player.able_pokemon_count>0 && !NativeTrainerRunner.scope
      id=data.fetch("id");t=foe(id);spec=data.fetch("trainer")
      expected=spec["name"]
      prior_partner=$PokemonGlobal.partner;prior_bgm=$PokemonGlobal.nextBattleBGM;prior_win=$PokemonGlobal.nextBattleVictoryBGM
      $PokemonGlobal.partner=nil
      scope={map:$game_map.map_id,role:role,token:token,opponents:[t],names:[expected],expected_sides:[1,1],
        dmax:spec["dmax"],ace:spec["ace"],seen:false}
      NativeTrainerRunner.scope=scope
      begin
        setBattleRule("single","nopartner","canLose","outcome",-1)
        if spec["dmax"]=="none"
          # Existing noDynamax rule is installed by DBK. If it refuses, fail
          # closed rather than silently altering an original no-Dynamax fight.
          setBattleRule("noDynamax","All")
        end
        music=music_for(id);win= victory_for(id)
        return nil unless music && win
        $PokemonGlobal.nextBattleBGM=RPG::AudioFile.new(music,100,100)
        $PokemonGlobal.nextBattleVictoryBGM=RPG::AudioFile.new(win,100,100)
        decision=TrainerBattle.start_core(t)
        return nil unless decision==1 && scope[:seen] && scope[:actual_sides]==scope[:expected_sides] &&
          scope[:actual_names]==[expected] && scope[:native_map]==scope[:map]
        {kind: :trainer,action:key,role:role,owner:host.owner_id,token:token,native:true,result: :win,
          decision:decision,team_key:id,enemy_names:scope[:actual_names],sides:scope[:actual_sides]}
      ensure
        NativeTrainerRunner.scope=nil
        $PokemonGlobal.partner=prior_partner
        $PokemonGlobal.nextBattleBGM=prior_bgm
        $PokemonGlobal.nextBattleVictoryBGM=prior_win
        $game_temp.clear_battle_rules if $game_temp && $game_temp.respond_to?(:clear_battle_rules)
      end
    end
    def multi(key,role,data,token,host)
      return nil unless @bound && host.region_key=="GALAR" && $game_map.map_id==@maps[role] &&
        $player.able_pokemon_count>0 && !NativeTrainerRunner.scope
      foes=data["enemy_keys"].map{|k|foe(k)};partner=foe(data["partner_key"])
      names=foes.map(&:name)
      prior_partner=$PokemonGlobal.partner;prior_bgm=$PokemonGlobal.nextBattleBGM;prior_win=$PokemonGlobal.nextBattleVictoryBGM
      partner.party.each{|pk|pk.owner=Pokemon::Owner.new_from_trainer(partner);pk.calc_stats}
      $PokemonGlobal.partner=[partner.trainer_type,partner.name,partner.id,partner.party]
      scope={map:$game_map.map_id,role:role,token:token,opponents:foes,names:names,expected_sides:[2,2],dmax:"none",seen:false}
      NativeTrainerRunner.scope=scope
      begin
        setBattleRule("double","canLose","outcome",-1)
        setBattleRule("noDynamax","All")
        music=music_for(role==:lab ? "brother_lab" : "lift_staff");win=victory_for("lift_staff")
        return nil unless music && win
        $PokemonGlobal.nextBattleBGM=RPG::AudioFile.new(music,100,100)
        $PokemonGlobal.nextBattleVictoryBGM=RPG::AudioFile.new(win,100,100)
        decision=TrainerBattle.start_core(*foes)
        return nil unless decision==1 && scope[:seen] && scope[:actual_sides]==[2,2] && scope[:actual_names]==names &&
          scope[:native_map]==scope[:map] && scope[:partner]==true
        {kind: :multi,action:key,role:role,owner:host.owner_id,token:token,native:true,result: :win,
          decision:decision,team_keys:data["enemy_keys"],partner_key:data["partner_key"],sides:scope[:actual_sides]}
      ensure
        NativeTrainerRunner.scope=nil
        $PokemonGlobal.partner=prior_partner
        $PokemonGlobal.nextBattleBGM=prior_bgm
        $PokemonGlobal.nextBattleVictoryBGM=prior_win
        $game_temp.clear_battle_rules if $game_temp && $game_temp.respond_to?(:clear_battle_rules)
      end
    end
    def callbacks
      {trainer:method(:start),multi:method(:multi)}
    end
    module Witness
      def pbStartBattle(*args,&block)
        s=NativeTrainerRunner.scope
        if s && $game_map && $game_map.map_id==s[:map] && Array(@opponent).length==s[:opponents].length &&
          Array(@opponent).zip(s[:opponents]).all?{|a,b|a.name==b.name && a.trainer_type==b.trainer_type}
          s[:seen]=true;s[:actual_names]=Array(@opponent).map(&:name)
          s[:actual_sides]=Array(@sideSizes).dup;s[:native_map]=$game_map.map_id;s[:partner]=!!$PokemonGlobal.partner
        end
        super
      end
    end
    module MacroVenue
      def qualify?(opponents)
        s=NativeTrainerRunner.scope
        if s && $game_map && $game_map.map_id==s[:map] && [:rose_roof,:plant_platform].include?(s[:role]) &&
          s[:dmax]=="gmax" && Array(opponents).length==1
          t=Array(opponents).first
          return :cup if t.is_a?(NPCTrainer) && MACRO_ACE[t.name]==t.party.last.species &&
            t.name==s[:names][0] && t.trainer_type.to_s.match?(/\A(?:GALARIAN_SWSH_|BLUE_GALAR_)/) &&
            MapIDGalarDynamax.region?
        end
        super
      end
      def configure_ace(t,role)
        s=NativeTrainerRunner.scope;ace=t.party.last
        if s && [:rose_roof,:plant_platform].include?(s[:role]) && ace && MACRO_ACE[t.name]==ace.species &&
           ace.hasGigantamaxForm? && role==:cup
          ace.gmax_factor=true
          return true
        end
        super
      end
    end
  end

  # Native gift helper for actual item grant with delta. No aliases guessed.
  # Letter/Card semantic keys must be supplied by verified alias map.
  class NativeGiftRunner
    def initialize(alias_map: {})
      @aliases=alias_map
    end
    def call(key,role,data,token,host)
      semantic=data.fetch("id");id=@aliases[semantic] || semantic.to_sym
      return nil if %w[CHARMANDER TYPENULL].include?(semantic) # separate Party/Box gift runner needed
      return nil unless GameData::Item.exists?(id) && $bag.respond_to?(:quantity)
      before=$bag.quantity(id)
      return nil unless pbReceiveItem(id)
      delta=$bag.quantity(id)-before
      return nil unless delta==1
      {kind: :gift,action:key,role:role,owner:host.owner_id,token:token,native:true,result: :received,
       gift_key:semantic,granted_delta:delta,item:id.to_s}
    end
  end
  # Native title grant MUST be hooked into the same regional API and only
  # entered by Controller after proven Leon win. No Hall map or E4 flag.
  class NativeTitleRunner
    def initialize(champion_milestone,title_finish_proc:)
      @milestone=champion_milestone;@finish=title_finish_proc
    end
    def call(key,role,data,token,host)
      return nil unless key==:local_title && role==:wyndon_arena && data["id"]=="galar_champion" &&
        host.region_key=="GALAR"
      reg=$PokemonGlobal.blue_regions
      return nil unless reg
      # Installed regional registry contains badges only. The explicit native
      # finalizer must award local title persistence without corrupting badges.
      return nil unless @finish.call==true
      return nil unless host.local_title?
      {kind: :title,action:key,role:role,owner:host.owner_id,token:token,native:true,result: :awarded,
       title_region:"GALAR",title_key:"galar_champion"}
    end
  end
end
