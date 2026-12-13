# frozen_string_literal: true
require_relative "alola_primary_v01_stoutland_search"

module BlueAlolaV01Route5Story
  P=BlueAlolaV01Paniola
  A=BlueAlolaFirstHauPrimary
  X=BlueAlolaV01Route2Beach
  L=BlueAlolaPrimaryV01Lab
  INV=BlueAlolaV01VerdantReward::INV
  FIELD=:@blue_alola_v01_route5_gladion
  TYPE=:ALOLA_V01_GLADION_QA
  HOOK=:blue_alola_v01_gladion_route5
  TEAM=[
    [:ZORUA,17,0,:ILLUSION,[:FEINTATTACK,:SCRATCH]].freeze,
    [:TYPENULL,18,2,:BATTLEARMOR,[:TACKLE,:PURSUIT]].freeze,
    [:ZUBAT,17,0,:INNERFOCUS,[:BITE,:WINGATTACK]].freeze,
  ].freeze
  PORTS={
    into_route5:[6043,[56,38],6,[47,1],[47,2],8,"Alola V01: Rancho para Rota 5",[0,6014,28,38,8,0]],
    into_ranch:[6014,[44,40],1,[28,39],[28,38],2,"Alola V01: Rota 5 para Rancho",[0,6043,47,2,2,0]],
    into_hill:[6014,[44,40],2,[0,25],[1,25],4,"Alola V01: Rota 5 para Brooklet Hill",[0,6045,56,8,4,0]],
    out_hill:[6045,[58,48],1,[57,8],[56,8],6,"Alola V01: Brooklet Hill para Rota 5",[0,6014,1,25,6,0]],
  }.freeze
  ACTORS={
    meet_gladion:[3,[15,26],[15,27],"Alola V01: Gladion na Rota 5","AlolaV01SkullGrunt"],
    meet_hau:[4,[14,26],[14,27],"Alola V01: Hau depois de Gladion","NPC_USUM_Hau"],
  }.freeze

  class << self
    attr_reader :outcome
    def active?; !!@active; end
    def say(line); pbMessage(line.dup); end
    def ask; pbConfirmMessage("Gladion: Quer mostrar a sua força?"); end

    def state
      root=P.state
      return nil unless root && root["stoutland"]
      row=$PokemonGlobal.instance_variable_get(FIELD)
      won=$game_self_switches[[6014,3,"A"]]==true
      return root.merge("gladion"=>"new","hau_revives"=>false).freeze if row.nil? && !won
      return nil unless row.is_a?(Hash) && won && [true,false].include?(row["hau_revives"])
      row if row==root.merge("gladion"=>"won","hau_revives"=>row["hau_revives"])
    end

    def params(key)
      [[12,"BlueAlolaV01Route5Story.#{key}?"],PORTS.fetch(key).last,[],[]]
    end

    def port_page?(e,key)
      _,_,_,p,_,_,name,_=PORTS.fetch(key)
      page=e && e.pages.first
      page && e.pages.length==1 && [e.name,e.x,e.y]==[name,*p] && page.trigger==0 &&
        page.graphic.opacity==0 && L.exact_commands?(page.list,[111,201,412,0],params(key))
    end

    def ready?
      ids=[6043,6014,6045]
      files=ids.map { |mid| "Data/Map#{mid}.rxdata" }
      return false unless files.all? { |f| File.file?(f) }
      stamp=files.map { |f| [File.size(f),File.mtime(f)] }
      return @ready if @stamp==stamp
      maps=ids.zip(files.map { |f| load_data(f) }).to_h
      @ready=!!(maps.values.map(&:tileset_id).uniq.length==1 && PORTS.all? { |key,(mid,size,id,_,_,_,_,_)|
        m=maps.fetch(mid)
        [m.width,m.height]==size && port_page?(m.events[id],key)
      })
      @stamp=stamp
      @ready
    rescue Errno::ENOENT,TypeError,NoMethodError,ArgumentError
      false
    end

    def port?(key)
      mark=state
      return false unless mark && ready? && (![:into_hill,:out_hill].include?(key) || mark["gladion"]=="won")
      *args,_=PORTS.fetch(key)
      e=X.actor(*args)
      e && L.exact_commands?(e.list,[111,201,412,0],params(key))
    end
    def into_route5?; port?(:into_route5); end
    def into_ranch?; port?(:into_ranch); end
    def into_hill?; port?(:into_hill); end
    def out_hill?; port?(:out_hill); end

    def owns?(key)
      id,tile,stand,label,sprite=ACTORS.fetch(key)
      e=X.actor(6014,[44,40],id,tile,stand,8,label)
      e && L.actor?(id,label,*tile,sprite) &&
        L.exact_commands?(e.list,[355,0],[["BlueAlolaV01Route5Story.#{key}"],[]])
    end

    def register_type
      if GameData::TrainerType.exists?(TYPE)
        return GameData::TrainerType.get(TYPE).real_name=="Gladion da Team Skull"
      end
      return false unless pbResolveBitmap("Graphics/Trainers/#{TYPE}")
      GameData::TrainerType.register(id:TYPE,real_name:"Gladion da Team Skull",gender:0,base_money:40,skill_level:100)
      GameData::TrainerType.exists?(TYPE)
    end

    def party
      return nil unless TEAM.all? { |sp,_,_,ab,moves| GameData::Species.exists?(sp) &&
        GameData::Ability.exists?(ab) && moves.all? { |id| GameData::Move.exists?(id) } }
      TEAM.map do |sp,lv,gender,ability,moves|
        p=Pokemon.new(sp,lv)
        p.gender=gender unless gender==2
        p.ability=ability
        p.item=nil
        p.moves=moves.map { |id| Pokemon::Move.new(id) }
        p
      end
    end

    def meet_gladion; @outcome=fight; end
    def fight
      attached=false
      mark=state
      return :unavailable unless mark && mark["gladion"]=="new" && ready? && owns?(:meet_gladion) &&
        !active? && !$player.party.empty? && $game_temp.battle_rules.empty? && !BattleCreationHelperMethods.skip_battle?
      return :missing_catalog unless register_type && (foes=party)
      say("Hau: Acabei de batalhar com ele. Ainda tenho muito para aprender.")
      say("Gladion: Faço alguns trabalhos para a Team Skull. Quero ficar mais forte ao lado de Type: Null.")
      return :declined unless ask
      return :unavailable unless owns?(:meet_gladion) && state==mark
      trainer=NPCTrainer.new("Gladion",TYPE,0)
      trainer.party=foes
      trainer.lose_text="Ainda não sou forte o bastante."
      @active=true
      attached=true
      decision=nil
      setBattleRule("single","canlose","cannotrun","outcomevar",-1)
      EventHandlers.add(:on_end_battle,HOOK,proc { |value,can_lose| decision=value if can_lose })
      result=TrainerBattle.start_core(trainer)
      A.need(result==decision && owns?(:meet_gladion) && state==mark,"Route 5 lost ownership of Gladion's fight")
      return :retry if result==2
      A.need(result==1,"Gladion win did not originate in the engine")
      say("Gladion: Type: Null, vamos continuar treinando. Não precisamos ficar aqui.")
      return :unavailable unless owns?(:meet_gladion) && state==mark
      $game_self_switches[[6014,3,"A"]]=true
      $PokemonGlobal.instance_variable_set(FIELD,mark.merge("gladion"=>"won").freeze)
      $game_map.need_refresh=true
      :won
    ensure
      if attached
        EventHandlers.remove(:on_end_battle,HOOK)
        $game_temp.clear_battle_rules
        @active=false
      end
    end

    def meet_hau
      @outcome=:unavailable
      mark=state
      return unless mark && mark["gladion"]=="won" && owns?(:meet_hau)
      return @outcome=:already_given if mark["hau_revives"]
      return @outcome=:missing_catalog unless GameData::Item.exists?(:REVIVE)
      old=INV.inventory
      unless $bag.can_add?(:REVIVE,3) && $bag.add(:REVIVE,3)
        A.need(INV.inventory==old,"failed set of Revives changed another item")
        say("Hau: Abra espaço e volte para buscar os três Revives. A entrada de Brooklet está aberta.")
        return @outcome=:bag_full
      end
      A.need(INV.inventory==old.merge(REVIVE:old.fetch(:REVIVE,0)+3),"wrong Hau prize")
      $PokemonGlobal.instance_variable_set(FIELD,mark.merge("hau_revives"=>true).freeze)
      say("Hau: Tome três Revives. Vou continuar treinando enquanto você procura Lana.")
      @outcome=:gift
    end
  end
end
