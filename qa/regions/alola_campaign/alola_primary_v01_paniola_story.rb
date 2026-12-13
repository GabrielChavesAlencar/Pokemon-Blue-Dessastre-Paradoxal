# frozen_string_literal: true
require_relative "alola_primary_v01_route4_corridor"

module BlueAlolaV01Paniola
  R=BlueAlolaV01Route4Corridor
  K=BlueAlolaV01IkiGrandTrial
  A=BlueAlolaFirstHauPrimary
  L=BlueAlolaPrimaryV01Lab
  X=BlueAlolaV01Route2Beach
  INV=K::INV
  FIELD=:@blue_alola_v01_paniola_story
  HOOK=:blue_alola_v01_paniola_hau
  TYPE=:ALOLAN_USUM_HAU
  PORTS={
    into_ranch:[6003,[44,42],4,[27,2],[27,3],8,"Alola V01: Paniola para o Rancho",[0,6043,13,35,8,0]],
    into_town:[6043,[56,38],1,[13,36],[13,35],2,"Alola V01: Rancho para Paniola",[0,6003,27,3,2,0]],
  }.freeze
  ACTORS={
    meet_hau:[6003,[44,42],3,[25,35],[25,36],8,"Alola V01: Hau em Paniola","NPC_USUM_Hau"],
    mallow:[6043,[56,38],2,[19,15],[19,16],8,"Alola V01: Mallow ensina Stoutland","AlolaV01LillieKanto"],
  }.freeze
  LEADS={
    "ROWLET"=>[:BRIONNE,16,1,:TORRENT,:NORMALIUMZ,[:AQUAJET,:DISARMINGVOICE,:POUND]],
    "LITTEN"=>[:DARTRIX,16,0,:OVERGROW,:NORMALIUMZ,[:RAZORLEAF,:PECK,:TACKLE]],
    "POPPLIO"=>[:TORRACAT,16,0,:BLAZE,:NORMALIUMZ,[:FIREFANG,:LICK,:SCRATCH]],
  }.transform_values(&:freeze).freeze
  COMPANIONS=[
    [:PIKACHU,15,0,:STATIC,nil,[:ELECTROBALL,:QUICKATTACK]].freeze,
    [:NOIBAT,14,0,:INFILTRATOR,nil,[:TACKLE,:BITE]].freeze,
  ].freeze

  class << self
    attr_reader :outcome
    def active?; !!@active; end
    def say(line); pbMessage(line.dup); end
    def ask; pbConfirmMessage("Hau: Quer ver o Poder Z do meu parceiro evoluído?"); end

    def state
      root=R::H.state
      return nil unless root && root["heahea"]=="route4" && LEADS.key?(root["starter"]) &&
        $game_self_switches[[6003,2,"A"]]
      row=$PokemonGlobal.instance_variable_get(FIELD)
      return root.merge("paniola_hau"=>"new","stoutland"=>false).freeze if row.nil?
      return nil unless row.is_a?(Hash) && %w[healed won rewarded].include?(row["paniola_hau"]) &&
        [false,true].include?(row["stoutland"]) && (!row["stoutland"] || row["paniola_hau"]!="healed")
      row if row==root.merge("paniola_hau"=>row["paniola_hau"],"stoutland"=>row["stoutland"])
    end

    def owns?(tag)
      map,dim,id,tile,at,face,name,sprite=ACTORS.fetch(tag)
      e=X.actor(map,dim,id,tile,at,face,name)
      e && L.actor?(id,name,*tile,sprite) &&
        L.exact_commands?(e.list,[355,0],[["BlueAlolaV01Paniola.#{tag}"],[]])
    end

    def params(key)
      [[12,"BlueAlolaV01Paniola.#{key}?"],PORTS.fetch(key).last,[],[]]
    end

    def port_ready?(e,key)
      _,_,_,tile,_,_,label,_=PORTS.fetch(key)
      page=e && e.pages.first
      page && e.pages.length==1 && [e.name,e.x,e.y]==[label,*tile] &&
        page.trigger==0 && page.graphic.opacity==0 &&
        L.exact_commands?(page.list,[111,201,412,0],params(key))
    end

    def ready?
      t,r=["Data/Map6003.rxdata","Data/Map6043.rxdata"]
      return false unless File.file?(t) && File.file?(r)
      stamp=[t,r].map { |q| [File.size(q),File.mtime(q)] }
      return @ready if @stamp==stamp
      town,ranch=[t,r].map { |q| load_data(q) }
      @ready=!!([town.width,town.height,ranch.width,ranch.height]==[44,42,56,38] &&
        town.tileset_id==ranch.tileset_id && port_ready?(town.events[4],:into_ranch) &&
        port_ready?(ranch.events[1],:into_town))
      @stamp=stamp
      @ready
    rescue Errno::ENOENT,TypeError,NoMethodError,ArgumentError
      false
    end

    def can_use?(key)
      s=state
      return false unless s && %w[won rewarded].include?(s["paniola_hau"]) && ready?
      *actor,_=PORTS.fetch(key)
      e=X.actor(*actor)
      e && L.exact_commands?(e.list,[111,201,412,0],params(key))
    end
    def into_ranch?; can_use?(:into_ranch); end
    def into_town?; can_use?(:into_town); end

    def source_team(starter)
      lead=LEADS[starter]
      return nil unless lead
      [lead,*COMPANIONS,[:EEVEE,starter=="POPPLIO" ? 16 : 14,0,:RUNAWAY,nil,[:BABYDOLLEYES,:QUICKATTACK]]]
    end

    def party(starter)
      specs=source_team(starter)
      return nil unless specs && specs.all? { |species,_,_,ability,item,moves|
        GameData::Species.exists?(species) && GameData::Ability.exists?(ability) &&
          (!item || GameData::Item.exists?(item)) && moves.all? { |id| GameData::Move.exists?(id) } }
      specs.map do |species,level,gender,ability,item,moves|
        p=Pokemon.new(species,level)
        p.gender=gender
        p.ability=ability
        p.item=item
        p.moves=moves.map { |v| Pokemon::Move.new(v) }
        p
      end
    end

    def meet_hau; @outcome=fight; end
    def fight
      attached=false
      mark=state
      return :unavailable unless mark && owns?(:meet_hau) && !active? && ready?
      return reward if mark["paniola_hau"]=="won"
      return :already_rewarded if mark["paniola_hau"]=="rewarded"
      return :unavailable if $player.party.empty? || !$game_temp.battle_rules.empty? || BattleCreationHelperMethods.skip_battle?
      return :missing_catalog unless GameData::TrainerType.exists?(TYPE) && GameData::Item.exists?(:ZRING) &&
        (foes=party(mark["starter"]))
      if mark["paniola_hau"]=="new"
        say("Hau: Eu também venci o Hala. Vou curar seu time antes da batalha!")
        return :unavailable unless owns?(:meet_hau) && state==mark
        $player.heal_party
        mark=mark.merge("paniola_hau"=>"healed").freeze
        $PokemonGlobal.instance_variable_set(FIELD,mark)
      end
      return :declined unless ask
      return :unavailable unless owns?(:meet_hau) && state==mark
      trainer=NPCTrainer.new("Hau",TYPE,4)
      trainer.party=foes
      trainer.items=[:ZRING]
      trainer.lose_text="Ainda quero ficar mais forte junto com meu parceiro!"
      decision=nil
      @active=true
      attached=true
      setBattleRule("single","canlose","cannotrun","outcomevar",-1)
      EventHandlers.add(:on_end_battle,HOOK,proc { |res,can_lose| decision=res if can_lose })
      result=TrainerBattle.start_core(trainer)
      A.need(result==decision && owns?(:meet_hau) && state==mark,"Paniola Hau lost its native battle proof")
      return :retry if result==2
      A.need(result==1,"Paniola Hau did not return a native win")
      $PokemonGlobal.instance_variable_set(FIELD,mark.merge("paniola_hau"=>"won").freeze)
      reward
    ensure
      if attached
        EventHandlers.remove(:on_end_battle,HOOK)
        $game_temp.clear_battle_rules
        @active=false
      end
    end

    def reward
      mark=state
      return :unavailable unless mark && mark["paniola_hau"]=="won" && owns?(:meet_hau)
      before=INV.inventory
      return :missing_catalog unless GameData::Item.exists?(:DIREHIT)
      unless $bag.add(:DIREHIT,1)
        A.need(INV.inventory==before,"Paniola Hau's bag deferral changed other inventory")
        say("Hau: Abra espaço na bolsa e volte para pegar seu Dire Hit.")
        return :bag_full
      end
      A.need(INV.inventory==before.merge(DIREHIT:before.fetch(:DIREHIT,0)+1),"Paniola Hau reward not single")
      $PokemonGlobal.instance_variable_set(FIELD,mark.merge("paniola_hau"=>"rewarded").freeze)
      $game_self_switches[[6003,3,"A"]]=true
      $game_map.need_refresh=true
      say("Hau: Pegue este Dire Hit. Vou passar no Rancho Paniola!")
      :rewarded
    end

    def mallow
      @outcome=:unavailable
      mark=state
      return unless mark && %w[won rewarded].include?(mark["paniola_hau"]) && ready? && owns?(:mallow) &&
        $bag.quantity(K::PAGER)>0
      return @outcome=:already_registered if mark["stoutland"]
      say("Mallow: Vou registrar Stoutland no seu Ride Pager. Ele ajuda a farejar itens escondidos.")
      say("Mallow: Siga pela Rota 5 até Brooklet Hill para encontrar a capitã Lana.")
      return unless state==mark && owns?(:mallow)
      $PokemonGlobal.instance_variable_set(FIELD,mark.merge("stoutland"=>true).freeze)
      @outcome=:stoutland
    end
  end
end
