# encoding: UTF-8
# INACTIVE native DBK adapter. Never grants or fabricates battle outcomes.
require_relative "NativeWildRunner"
module MapIDGalarFinale
  class NativeMaxRaidRunner
    class Unsupported < StandardError;end
    def self.scope;@scope;end
    def self.scope=(s);@scope=s;end
    def initialize(catalog,role_maps:,identity_guard_proc:,ally_builder:)
      @catalog=catalog;@maps=role_maps;@guard=identity_guard_proc;@allies=ally_builder
    end
    def bind!
      raise Unsupported,"DBK unavailable" unless defined?(WildBattle) && WildBattle.respond_to?(:start_core) &&
        Battle.method_defined?(:pbStartBattle) && Battle.method_defined?(:pbAttackPhase) &&
        Battle.method_defined?(:pbEndOfRoundPhase) && Battle.method_defined?(:pbDynamax) &&
        Battle.method_defined?(:pbRecallAndReplace) && Battle::Battler.method_defined?(:pbUseMove) &&
        Battle::Battler.method_defined?(:pbReduceHP)
      raise Unsupported,"uncertified identity/ally source" unless @guard.respond_to?(:call) && @allies.respond_to?(:call)
      Battle.prepend(BattleWitness) unless Battle.ancestors.include?(BattleWitness)
      Battle::Battler.prepend(BattlerWitness) unless Battle::Battler.ancestors.include?(BattlerWitness)
      true
    end
    def call(key,role,data,token,host)
      d=data["wild"];return nil unless d && %w[story_raid_capture forced_dynamax_raid forced_dynamax_solo].include?(d["kind"])
      return nil unless host.region_key=="GALAR" && $game_map && @maps[role]==$game_map.map_id &&
        !$game_temp.in_battle && $player.able_pokemon_count>0 && !NativeMaxRaidRunner.scope
      names=Array(d["summon_allies"]||d["allies"]); capture=d["capture"]==true
      return nil if capture && !host.capture_space?
      # Only scoped, already validated venues are allowed.
      meta=GameData::MapMetadata.try_get($game_map.map_id)
      return nil unless meta && meta.flags.include?("PowerSpot") && (!capture || meta.flags.include?("EternaSpot"))
      spec=d.fetch("pokemon").dup
      # Start in base form. Native DBK applies actual Dynamax/Eternamax transformation.
      spec["form"]=0
      pk=NativeWildRunner.new(@catalog,role_maps:@maps,identity_guard_proc:@guard).build(spec)
      return nil unless pk.respond_to?(:immunities=) && pk.respond_to?(:hp_level=)
      pk.immunities=(Array(pk.immunities)+[:RAIDBOSS]).uniq
      pk.hp_level=3
      partner=names.empty? ? nil : @allies.call(names,host,d)
      return nil unless names.empty? || (partner.is_a?(Array) && partner.length==4 && partner[3].length==names.length)
      ids=partner ? partner[3].map(&:personalID) : []
      return nil unless ids.uniq.length==names.length
      s={token:token,map:$game_map.map_id,pid:pk.personalID,level:pk.level,species:pk.species.to_s,form:0,names:names,ally_ids:ids,actors:{},moves:{},switched:false,
         seen:false,dmax:false,actual_form:nil,scripted:0,required_scripted:d.fetch("first_turns_scripted",0),
         expected_sides:names.empty? ? [1,1] : [3,1],capture:capture}
      identity="#{host.owner_id}:#{pk.personalID}"
      prior_partner=$PokemonGlobal.partner;prior_bgm=$PokemonGlobal.nextBattleBGM;prior_win=$PokemonGlobal.nextBattleVictoryBGM
      NativeMaxRaidRunner.scope=s
      begin
        $PokemonGlobal.partner=partner
        setBattleRule(names.empty? ? "single" : "3v1","canLose","outcome",-1)
        setBattleRule("wilddynamax","nobag")
        if capture
          track=Array(@catalog["music"]["capture_eternatus"]).find{|n|File.file?(File.join("Audio","BGM",n))}
          rule={capture_chance:100,flee_msg:"Eternatus escapou. Tente novamente."}
          rule[:capture_bgm]=track.sub(/\.ogg\z/,"") if track
          setBattleRule("raidstylecapture",rule)
        else
          setBattleRule("nevercapture")
        end
        tracks=@catalog["music"][capture ? "eternatus" : "hero_capture"]
        track=(Array(tracks)+["SwSh 143 Battle! (Legendary Max Raid).ogg"]).find{|n|File.file?(File.join("Audio","BGM",n))}
        return nil unless track
        $PokemonGlobal.nextBattleBGM=RPG::AudioFile.new(track.sub(/\.ogg\z/,""),100,100)
        victory=Dir.glob(File.join("Audio","BGM","SwSh 011 Victory!*")).find{|n|File.file?(n)}
        $PokemonGlobal.nextBattleVictoryBGM=RPG::AudioFile.new(File.basename(victory,".ogg"),100,100) if victory
        decision=@guard.call(pk,s){WildBattle.start_core(pk)}
        return nil unless s[:seen] && s[:dmax] && s[:scripted]==s[:required_scripted] &&
          s[:ally_ids].all?{|id|s[:moves][id]} && s[:actual_form]==d["pokemon"].fetch("form",0)
        return nil unless decision==(capture ? 4 : 1)
        if capture
          snapshot=host.owned_snapshot
          return nil unless snapshot && snapshot[identity] && snapshot[identity][:species]=="ETERNATUS" &&
            snapshot[identity][:form]==d["catch_form"]
        end
        {kind: :wild,action:key,role:role,owner:host.owner_id,token:token,native:true,
          result:capture ? :capture : :win,decision:decision,encounter_key:data["id"],
          species:pk.species.to_s,opponent_form:s[:actual_form],captured_identity:capture ? identity : nil,
          raid_victory:true,dynamax:true,allies:names,scripted_turns:s[:scripted],raid_layout:names.empty? ? "1v1" : "3v1_rotation",
          allies_active_verified:s[:ally_ids].map{|id|s[:moves][id]}}
      rescue Unsupported => e
        pbMessage("O confronto Max ainda não está disponível. Nenhum evento foi concluído.")
        nil
      ensure
        NativeMaxRaidRunner.scope=nil
        $PokemonGlobal.partner=prior_partner
        $PokemonGlobal.nextBattleBGM=prior_bgm
        $PokemonGlobal.nextBattleVictoryBGM=prior_win
        $game_temp.clear_battle_rules if $game_temp.respond_to?(:clear_battle_rules)
      end
    end
    module BattleWitness
      def raidRules
        s=NativeMaxRaidRunner.scope
        return {style: :Max,shield_hp:0} if s
        defined?(super) ? super : {}
      end
      def pbGetOwnerIndexFromBattlerIndex(index)
        s=NativeMaxRaidRunner.scope
        return index==0 ? 0 : 1 if s && !s[:ally_ids].empty? && index%2==0
        super
      end
      def pbStartBattle(*args,&block)
        s=NativeMaxRaidRunner.scope
        if s
          p=Array(@party2).first
          raise Unsupported,"battle identity mismatch" unless $game_map.map_id==s[:map] &&
            Array(@party2).length==1 && p && p.personalID==s[:pid] && p.level==s[:level] && p.species.to_s==s[:species] &&
            Array(@sideSizes)==s[:expected_sides] && Array(@opponent).empty?
          raise Unsupported,"partner roster mismatch" unless s[:ally_ids].all?{|id|Array(@party1).compact.any?{|x|x.personalID==id}}
          s[:seen]=true
        end
        super
      end
      def pbDynamax(index,*args,&block)
        r=super
        s=NativeMaxRaidRunner.scope
        if s && index%2==1
          b=@battlers[index]
          if b && b.pokemon.personalID==s[:pid] && (b.dynamax? || (b.respond_to?(:emax?) && b.emax?))
            s[:dmax]=true;s[:actual_form]=b.pokemon.form
          end
        end
        r
      end
      def pbAttackPhase(*args,&block)
        s=NativeMaxRaidRunner.scope
        if s && s[:scripted]<s[:required_scripted]
          pbDynamax(1) if s[:scripted]==0 && !s[:dmax]
          pbDisplay("O poder de Eternatus impede os ataques!")
          s[:scripted]+=1
          pbDisplay("Os dois heróis respondem ao chamado!") if s[:scripted]==s[:required_scripted]
          return
        end
        super
      end
      def pbEndOfRoundPhase(*args,&block)
        r=super
        s=NativeMaxRaidRunner.scope
        if s && @decision==0 && s[:ally_ids].size==3 && !s[:switched] &&
           s[:moves][s[:ally_ids][1]]
          old=@battlers.find{|x|x && x.pokemon && x.pokemon.personalID==s[:ally_ids][1]}
          slot=Array(@party1).index{|x|x && x.personalID==s[:ally_ids][2]}
          if old && slot && !old.fainted?
            pbRecallAndReplace(old.index,slot)
            s[:switched]=true if @battlers[old.index].pokemon.personalID==s[:ally_ids][2]
          end
        end
        r
      end
    end
    module BattlerWitness
      def makeDynamax(*args,&block)
        r=super
        s=NativeMaxRaidRunner.scope
        if s && pokemon && pokemon.personalID==s[:pid] && (dynamax? || (respond_to?(:emax?) && emax?))
          s[:dmax]=true;s[:actual_form]=pokemon.form
        end
        r
      end
      def pbUseMove(*args,&block)
        r=super
        s=NativeMaxRaidRunner.scope
        if s && pokemon && s[:ally_ids].include?(pokemon.personalID) && s[:scripted]>=s[:required_scripted]
          s[:moves][pokemon.personalID]=s[:moves].size+1 unless s[:moves].key?(pokemon.personalID)
        end
        r
      end
      def pbReduceHP(amount,*args,&block)
        s=NativeMaxRaidRunner.scope
        if s && pokemon && pokemon.personalID==s[:pid] &&
           (s[:scripted]<s[:required_scripted] || !s[:ally_ids].all?{|id|s[:moves][id]}) && amount>=hp
          amount=[hp-1,0].max
          return 0 if amount<=0
        end
        super(amount,*args,&block)
      end
    end
  end
# A validated native partner party, with a real Pokémon per named ally.
  class NativeRaidAllies
    def initialize(catalog,trainer_type:,starter_proc:,edition_proc:)
      @catalog=catalog;@type=trainer_type;@starter=starter_proc;@edition=edition_proc
    end
    def call(names,host,d)
      return nil unless GameData::TrainerType.exists?(@type)
      starter=@starter.call.to_s.downcase
      hop=@catalog.fetch("trainers").fetch("hop_post_#{starter}").fetch("team").last
      specs={"HOP"=>hop,
        "ZACIAN"=>{"species"=>"ZACIAN","form"=>1,"level"=>70,"moves"=>%w[BEHEMOTHBLADE SACREDSWORD PLAYROUGH CRUNCH],"item"=>"RUSTEDSWORD"},
        "ZAMAZENTA"=>{"species"=>"ZAMAZENTA","form"=>1,"level"=>70,"moves"=>%w[BEHEMOTHBASH CLOSECOMBAT IRONHEAD CRUNCH],"item"=>"RUSTEDSHIELD"},
        "PIERS"=>{"species"=>"OBSTAGOON","level"=>60,"moves"=>%w[OBSTRUCT NIGHTSLASH COUNTER THROATCHOP]},
        "MILO"=>{"species"=>@edition.call.to_s.downcase=="sword" ? "FLAPPLE" : "APPLETUN","level"=>60,
          "moves"=>@edition.call.to_s.downcase=="sword" ? %w[GRAVAPPLE DRAGONRUSH ACROBATICS GROWTH] : %w[APPLEACID DRAGONPULSE RECOVER BODYSLAM]},
        "NESSA"=>@catalog.fetch("trainers").fetch("nessa_cup").fetch("team").last,
        "KABU"=>{"species"=>"CENTISKORCH","level"=>60,"moves"=>%w[FIRELASH LEECHLIFE COIL POWERWHIP]}}
      t=NPCTrainer.new("Aliados de Galar",@type)
      runner=NativeWildRunner.new(@catalog,role_maps:{})
      party=names.map do |n|
        pk=runner.build(specs.fetch(n));pk.owner=Pokemon::Owner.new_from_trainer(t);pk
      end
      [t.trainer_type,t.name,t.id,party]
    end
  end

end
