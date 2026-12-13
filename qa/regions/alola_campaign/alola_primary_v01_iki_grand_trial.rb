# frozen_string_literal: true
require_relative "alola_primary_v01_route3_return"

module BlueAlolaV01IkiGrandTrial
  R=BlueAlolaV01Route3Hau
  X=BlueAlolaV01Route2Beach
  L=BlueAlolaPrimaryV01Lab
  A=BlueAlolaFirstHauPrimary
  INV=BlueAlolaV01VerdantReward::INV
  MAP=6000
  FIELD=:@blue_alola_v01_melemele_grand_trial
  TYPE=:ALOLA_V01_KAHUNA_QA
  HOOK=:blue_alola_v01_hala_grand_trial
  ENTER=:blue_alola_v01_hala_platform
  CRYSTAL=:FIGHTINIUMZ
  PAGER=:ALOLA_USUM_RIDE_PAGER
  TM=:TM54
  PHASES=%w[ready won registered finished].freeze
  ACTORS={
    7=>[[17,11],[17,12],"Grande Desafio de Hala","AlolaV01HalaKanto","meet_hala"],
    8=>[[19,12],[19,13],"Kukui apos Hala","AlolaV01IkiKukuiKanto","meet_kukui"],
  }.transform_values(&:freeze).freeze
  TEAM=[
    [:MACHOP,15,:GUTS,nil,[:KARATECHOP,:REVENGE,:FOCUSENERGY]].freeze,
    [:MAKUHITA,15,:THICKFAT,nil,[:ARMTHRUST,:SANDATTACK,:FAKEOUT]].freeze,
    [:CRABRAWLER,16,:IRONFIST,CRYSTAL,[:PURSUIT,:POWERUPPUNCH,:LEER]].freeze,
  ].freeze

  class << self
    attr_reader :outcome
    def active?; !!@fighting; end
    def say(line); pbMessage(line.dup); end
    def ask; pbConfirmMessage("Hala: Está pronto para o grande desafio de Melemele?"); end
    def name(id); "Alola V01: "+ACTORS.fetch(id)[2]; end
    def call(id); "BlueAlolaV01IkiGrandTrial."+ACTORS.fetch(id)[4]; end

    def record(mark,phase)
      advanced=["registered","finished"].include?(phase)
      mark.merge("hala_trial"=>phase,"stamp"=>(advanced ? "melemele" : nil),
        "ride"=>(advanced ? "tauros-charge" : nil)).freeze
    end

    def state
      root=R.state
      return nil unless root && root["rival"]=="advised"
      row=$PokemonGlobal.instance_variable_get(FIELD)
      return record(root,"ready") if row.nil?
      return nil unless row.is_a?(Hash) && PHASES.drop(1).include?(row["hala_trial"])
      row if row==record(root,row["hala_trial"])
    end

    def candidate?
      m=$game_map
      m && m.map_id==MAP && [m.width,m.height]==[40,38] &&
        ACTORS.all? { |id,(tile,_,_,_,_)| m.events[id] && [m.events[id].x,m.events[id].y,m.events[id].name]==[*tile,name(id)] }
    end

    def show_platform!
      root=state
      return false unless root && candidate?
      (3..6).each { |id| $game_self_switches[[MAP,id,"D"]]=true }
      $game_self_switches[[MAP,7,"A"]]=true
      $game_self_switches[[MAP,8,"A"]]=true if ["registered","finished"].include?(root["hala_trial"])
      $game_map.need_refresh=true
      true
    end

    def prepare_catalog!
      if !GameData::Item.exists?(PAGER)
        GameData::Item.register(id:PAGER,real_name:"Ride Pager",
          real_description:"Chama Pokémon de Montaria registrados no desafio de Alola.",
          pocket:GameData::Item.get(:TOWNMAP).pocket,price:0,consumable:false,flags:["KeyItem"])
      end
      pager=GameData::Item.get(PAGER)
      pager.is_key_item? && pager.real_name=="Ride Pager"
    end

    def install!
      return false unless prepare_catalog!
      EventHandlers.add(:on_enter_map,ENTER,proc { show_platform! })
      show_platform! if $game_map
      true
    end

    def actor(id)
      tile,stand,_,sprite,_=ACTORS.fetch(id)
      e=X.actor(MAP,[40,38],id,tile,stand,8,name(id))
      e && L.actor?(id,name(id),*tile,sprite) && L.exact_commands?(e.list,[355,0],[[call(id)],[]])
    end

    def team
      return nil unless TEAM.all? { |species,_,ability,item,moves| GameData::Species.exists?(species) &&
        GameData::Ability.exists?(ability) && (!item || GameData::Item.exists?(item)) &&
        moves.all? { |name| GameData::Move.exists?(name) } }
      TEAM.map do |species,level,ability,item,moves|
        p=Pokemon.new(species,level)
        p.gender=0
        p.ability=ability
        p.item=item
        p.moves=moves.map { |id| Pokemon::Move.new(id) }
        p
      end
    end

    def register_hala
      if GameData::TrainerType.exists?(TYPE)
        row=GameData::TrainerType.get(TYPE)
        return row.real_name=="Kahuna da ilha" && row.base_money==160
      end
      return false unless pbResolveBitmap("Graphics/Trainers/#{TYPE}")
      GameData::TrainerType.register(id:TYPE,real_name:"Kahuna da ilha",gender:0,base_money:160,skill_level:100)
      GameData::TrainerType.exists?(TYPE)
    end

    def put_once(*items)
      before=INV.inventory
      add=items.uniq.reject { |id| before.fetch(id,0).positive? }
      return false unless add.all? { |id| $bag.can_add?(id,1) }
      after=before.merge(add.to_h { |id| [id,1] })
      return true if add.all? { |id| $bag.add(id,1) } && INV.inventory==after
      add.each do |id|
        n=$bag.quantity(id)-before.fetch(id,0)
        $bag.remove(id,n) if n>0
      end
      A.need(INV.inventory==before,"Hala reward rollback rolled back the wrong items")
      false
    end

    def meet_hala; @outcome=interact_hala; end
    def interact_hala
      attached=false
      st=state
      return :unavailable unless st && actor(7) && candidate? && !active?
      phase=st["hala_trial"]
      return :already_awarded if %w[registered finished].include?(phase)
      return grant if phase=="won"
      return :unavailable if $player.party.empty? || !$game_temp.battle_rules.empty? || BattleCreationHelperMethods.skip_battle?
      return :missing_catalog unless register_hala && GameData::Item.exists?(:ZRING) && (team=team())
      return :declined unless ask
      return :unavailable unless state==st && actor(7)
      challenger=NPCTrainer.new("Hala",TYPE,0)
      challenger.party=team
      challenger.items=[:ZRING]
      challenger.lose_text="Você mostrou a força que Ilima viu em você!"
      decision=nil
      @fighting=true
      attached=true
      setBattleRule("single","canlose","cannotrun","outcomevar",-1)
      EventHandlers.add(:on_end_battle,HOOK,proc { |result,can_lose| decision=result if can_lose })
      result=TrainerBattle.start_core(challenger)
      A.need(result==decision && actor(7) && state==st,"Iki Grand Trial did not finish through the native battle")
      return :retry if result==2
      A.need(result==1,"Iki Grand Trial received a non-victory")
      $PokemonGlobal.instance_variable_set(FIELD,record(R.state,"won"))
      grant
    ensure
      if attached
        EventHandlers.remove(:on_end_battle,HOOK)
        $game_temp.clear_battle_rules
        @fighting=false
      end
    end

    def grant
      st=state
      return :unavailable unless st && st["hala_trial"]=="won" && actor(7)
      crystal=GameData::Item.try_get(CRYSTAL)
      return :missing_catalog unless crystal && crystal.is_key_item? && crystal.has_flag?("ZCrystal") && prepare_catalog!
      unless put_once(CRYSTAL,PAGER)
        say("Hala: Abra espaço na bolsa e fale comigo de novo. Você já venceu o desafio.")
        return :bag_full
      end
      $PokemonGlobal.instance_variable_set(FIELD,record(R.state,"registered"))
      $game_self_switches[[MAP,8,"A"]]=true
      $game_map.need_refresh=true
      say("Hala: Você ganhou o Fightinium Z e o selo de Melemele. Registrei o Tauros no seu Ride Pager!")
      :registered
    end

    def meet_kukui
      st=state
      @outcome=:unavailable
      return unless st && actor(8) && %w[registered finished].include?(st["hala_trial"])
      return @outcome=:already_finished if st["hala_trial"]=="finished"
      tm=GameData::Item.try_get(TM)
      return @outcome=:missing_catalog unless tm && tm.move==:FALSESWIPE
      unless put_once(TM)
        say("Kukui: Volte quando tiver espaço para o TM54.")
        return @outcome=:bag_full
      end
      $PokemonGlobal.instance_variable_set(FIELD,record(R.state,"finished"))
      say("Kukui: Leve o TM54, False Swipe. Ele ajuda a capturar Pokémon sem nocauteá-los.")
      @outcome=:finished
    end
  end
end
