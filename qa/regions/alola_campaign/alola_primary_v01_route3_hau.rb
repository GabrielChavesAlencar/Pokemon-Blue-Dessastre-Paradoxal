# frozen_string_literal: true
require_relative "alola_primary_v01_seaward_rescue"

module BlueAlolaV01Route3Hau
  S=BlueAlolaV01SeawardRescue
  M=BlueAlolaV01MeadowPath
  X=BlueAlolaV01Route2Beach
  L=BlueAlolaPrimaryV01Lab
  A=BlueAlolaFirstHauPrimary
  MAP=6012
  TYPE=:ALOLAN_USUM_HAU
  FIELD=:@blue_alola_v01_route3_hau
  HOOK=:blue_alola_v01_route3_hau
  ROW={
    3=>[[23,16],[23,17],"Hau depois de Nebby","NPC_USUM_Hau","meet_hau"],
    4=>[[25,16],[25,17],"Kukui indica Hala","AlolaV01KukuiKanto","meet_kukui"],
  }.transform_values(&:freeze).freeze
  LEADS={
    "ROWLET"=>[:POPPLIO,13,1,:TORRENT,:SITRUSBERRY,[:WATERGUN,:GROWL,:DISARMINGVOICE,:BABYDOLLEYES]],
    "LITTEN"=>[:ROWLET,13,0,:OVERGROW,:SITRUSBERRY,[:LEAFAGE,:GROWL,:PECK,:ASTONISH]],
    "POPPLIO"=>[:LITTEN,13,0,:BLAZE,:SITRUSBERRY,[:EMBER,:GROWL,:LICK,:LEER]],
  }.transform_values(&:freeze).freeze
  FOLLOW=[
    [:NOIBAT,11,0,:INFILTRATOR,nil,[:SUPERSONIC,:TACKLE,:ABSORB,:GUST]].freeze,
    [:PIKACHU,12,0,:STATIC,nil,[:THUNDERSHOCK,:GROWL,:PLAYNICE,:QUICKATTACK]].freeze,
  ].freeze
  class << self
    attr_reader :outcome
    def active?; !!@fighting; end
    def say(line); pbMessage(line.dup); end
    def name(id); "Alola V01: "+ROW.fetch(id)[2]; end
    def script(id); "BlueAlolaV01Route3Hau."+ROW.fetch(id)[4]; end

    def owned_page?(event,id)
      tile,_,_,sprite,_=ROW.fetch(id)
      return false unless event && [event.name,event.x,event.y]==[name(id),*tile] &&
        event.pages.length==(id==3 ? 3 : 2)
      event.pages.each_with_index.all? do |p,j|
        cond=p.condition
        show=j==1
        p.trigger==0 && p.through==!show && p.graphic.character_name==(show ? sprite : "") &&
          !cond.switch1_valid && !cond.switch2_valid && !cond.variable_valid &&
          cond.self_switch_valid==(j>0) && cond.self_switch_ch==(j==2 ? "B" : "A") &&
          L.exact_commands?(p.list,show ? [355,0] : [0],show ? [[script(id)],[]] : [[]])
      end
    end

    def prepare_arrival!
      s=S.state
      return false unless s && s["seaward"]=="rescued"
      path="Data/Map6012.rxdata"
      return false unless File.file?(path)
      m=load_data(path)
      return false unless [m.width,m.height]==[43,44] && ROW.keys.all? { |id| owned_page?(m.events[id],id) }
      $game_self_switches[[MAP,3,"A"]]=true
      true
    end

    def state
      before=S.state
      return nil unless before && before["seaward"]=="rescued" && LEADS.key?(before["starter"])
      value=$PokemonGlobal.instance_variable_get(FIELD)
      won=$game_self_switches[[MAP,3,"B"]]==true
      shown=$game_self_switches[[MAP,4,"A"]]==true
      return nil unless won==shown
      return before.merge("rival"=>"waiting").freeze if value.nil? && !won
      return nil unless won && value.is_a?(Hash) && ["won","advised"].include?(value["rival"])
      value if value==before.merge("rival"=>value["rival"])
    end

    def actor(id)
      tile,stand,_,sprite,_=ROW.fetch(id)
      e=X.actor(MAP,[43,44],id,tile,stand,8,name(id))
      e && L.actor?(id,name(id),*tile,sprite) && L.exact_commands?(e.list,[355,0],[[script(id)],[]])
    end

    def features(starter)
      lead=LEADS[starter]
      lead ? [lead,*FOLLOW] : nil
    end

    def party(starter)
      specs=features(starter)
      return nil unless specs && specs.all? { |species,_,_,ability,item,moves|
        GameData::Species.exists?(species) && GameData::Ability.exists?(ability) &&
          (!item || GameData::Item.exists?(item)) && moves.all? { |id| GameData::Move.exists?(id) } }
      specs.map do |species,lv,gender,ability,item,moves|
        p=Pokemon.new(species,lv)
        p.gender=gender
        p.ability=ability
        p.item=item
        p.moves=moves.map { |id| Pokemon::Move.new(id) }
        p
      end
    end

    def meet_hau; @outcome=fight; end
    def fight
      attached=false
      mark=state
      return :unavailable unless mark && mark["rival"]=="waiting" && !active? && actor(3) &&
        M.ready? && !$player.party.empty? && $game_temp.battle_rules.empty? && !BattleCreationHelperMethods.skip_battle?
      return :missing_catalog unless GameData::TrainerType.exists?(TYPE) && (opponents=party(mark["starter"]))
      say("Hau: Você achou o Nebby! Vamos ver o quanto a gente ficou mais forte desde o festival?")
      return :unavailable unless actor(3) && state==mark
      coach=NPCTrainer.new("Hau",TYPE,3)
      coach.party=opponents
      coach.lose_text="Foi por pouco! Eu quero ficar ainda mais forte."
      decision=nil
      @fighting=true
      attached=true
      setBattleRule("single","canlose","cannotrun","outcomevar",-1)
      EventHandlers.add(:on_end_battle,HOOK,proc { |result,can_lose| decision=result if can_lose })
      real=TrainerBattle.start_core(coach)
      A.need(real==decision && actor(3) && state==mark,"Route 3 Hau did not finish round-trip through the native battle")
      return :retry if real==2
      A.need(real==1,"invalid Route 3 Hau victory")
      $game_self_switches[[MAP,3,"B"]]=true
      $game_self_switches[[MAP,4,"A"]]=true
      $PokemonGlobal.instance_variable_set(FIELD,mark.merge("rival"=>"won").freeze)
      $game_map.need_refresh=true
      :won
    ensure
      if attached
        EventHandlers.remove(:on_end_battle,HOOK)
        $game_temp.clear_battle_rules
        @fighting=false
      end
    end

    def meet_kukui
      mark=state
      @outcome=:unavailable
      return unless mark && ["won","advised"].include?(mark["rival"]) && M.ready? && actor(4)
      say("Kukui: Passou pela prova do Ilima. Agora vá a Iki e enfrente o Kahuna Hala no grande desafio!")
      return unless state==mark && actor(4)
      if mark["rival"]=="won"
        $PokemonGlobal.instance_variable_set(FIELD,mark.merge("rival"=>"advised").freeze)
        @outcome=:advised
      else
        @outcome=:reminder
      end
    end
  end
end
