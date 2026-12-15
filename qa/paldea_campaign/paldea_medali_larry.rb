# The Treasure Eatery Gym Test can be solved without winning the optional clue battles.
# Original test and trainers shown in https://www.youtube.com/watch?v=VOYSW13wk4g&t=798s .
module PaldeaMedali
  H=PaldeaTreasureHunt
  A=H::A
  F=H::F
  B=PaldeaGymBattleKit
  MAP=8009
  BASE="paldea.medali".freeze
  OPEN=BASE+".registered.v1"
  ORDER=BASE+".secret_menu.v1"
  BADGE=BASE+".larry.won.v1"
  REWARD=BASE+".facade.v1"
  TM=:PALDEA_TM025_FACADE
  FLAG="PaldeaMedaliFacade"
  ANSWER=[:rice,:medium,:crispy,:lemon].freeze
  MENUS=[
    [[:omelet,"Omelete"],[:rice,"Bolinhos de arroz grelhados"],[:steak,"Bife"],[:pasta,"Massa"]],
    [[:small,"Pequena"],[:medium,"Média"],[:large,"Grande"]],
    [[:light,"Levemente tostada, estilo Ember"],[:well,"Bem passada, estilo Flamethrower"],[:crispy,"Extracrocante, estilo Fire Blast"]],
    [[:cheese,"Queijo em pó"],[:lemon,"Limão"],[:plain,"Sem acompanhamento"]],
  ].map { |options| options.map(&:freeze).freeze }.freeze
  PROMPTS=["Qual é o prato?","Qual o tamanho da porção?","Qual é o ponto?","Com qual acompanhamento?"].freeze
  LABEL={
    street_gym:"Medali gym door",gym_exit:"Exit Medali reception",
    street_eatery:"Treasure Eatery entrance",eatery_exit:"Exit Treasure Eatery",
    register:"Medali gym reception",menu:"Waiter at Treasure Eatery",guest:"Office worker at Treasure Eatery",
    court_enter:"Waiter escorts to Larry",court_exit:"Return to Treasure Eatery",
    larry:"Larry in the Treasure Eatery court",santiago:"Santiago the student",gisela:"Gisela the student",
    adara:"Adara the student",stand:"Ice cream stand clue",stairs:"Stairs clue",bird:"Squawkabilly clue",
  }.freeze
  STUDENTS={
    santiago:["Santiago",:PALDEA_QA_MEDALI_STUDENT,[[:DUNSPARCE,34,nil,nil,0,nil].freeze].freeze].freeze,
    gisela:["Gisela",:PALDEA_QA_MEDALI_STUDENT,[[:URSARING,34,nil,nil,0,nil].freeze].freeze].freeze,
    adara:["Adara",:PALDEA_QA_MEDALI_STUDENT,[[:GUMSHOOS,34,nil,nil,0,nil].freeze,[:GREEDENT,34,nil,nil,0,nil].freeze].freeze].freeze,
  }.freeze
  TEAM=[
    [:KOMALA,35,:COMATOSE,[:YAWN,:SUCKERPUNCH,:SLAM].freeze,1,nil].freeze,
    [:DUDUNSPARCE,35,:SERENEGRACE,[:HYPERDRILL,:DRILLRUN,:GLARE].freeze,1,nil].freeze,
    [:STARAPTOR,36,:INTIMIDATE,[:FACADE,:AERIALACE].freeze,0,:NORMAL].freeze,
  ].freeze
  HINTS={
    guest:"No prato da casa, eu sempre coloco um pouco de limão.",
    santiago:"Preste atenção ao Pokémon azul perto da praça.",
    bird:"Médio! Médio!",
    gisela:"Observe a área escura embaixo da escadaria.",
    stairs:"A placa recomenda deixar o prato bem crocante: estilo Fire Blast.",
    adara:"Tem alguma coisa fora do lugar no cardápio da sorveteria.",
    stand:"Sorvetes de morango, baunilha e... bolinho de arroz grelhado?",
  }.freeze

  def self.owned?(map,event,id,key)
    map && map.map_id==MAP && LABEL.key?(key) && F.owner?(map,event,id,"Paldea: #{LABEL.fetch(key)} [QA]")
  end

  def self.registered?(world)
    H.briefed?(world) && A.current_state(world)[OPEN]==true
  end

  def self.passed?(world)
    registered?(world) && A.current_state(world)[ORDER]==true
  end

  def self.badge?(world)
    passed?(world) && A.current_state(world)[BADGE]==true
  end

  def self.apply(world,map,event,id,key,answers=nil)
    return :wrong_owner unless [:register,:menu].include?(key) && owned?(map,event,id,key)
    return :briefing_required unless H.briefed?(world)
    rows=A.current_state(world)
    if key==:register
      return :already_registered if registered?(world)
      world.instance_variable_set(A::STORE,rows.merge(OPEN=>true).freeze)
      return :registered
    end
    return :registration_required unless registered?(world)
    return :already_passed if passed?(world)
    return :bad_order unless answers==ANSWER
    world.instance_variable_set(A::STORE,rows.merge(ORDER=>true).freeze)
    :passed
  end

  def self.claim(world,bag,machine)
    return :no_badge unless badge?(world)
    rows=A.current_state(world)
    return :already_claimed if rows[REWARD]
    return :machine_unavailable unless machine.call
    return :reward_pending unless bag.can_add?(TM,1)
    pockets=bag.pockets
    before=Marshal.load(Marshal.dump(pockets))
    count=bag.quantity(TM)
    begin
      unless bag.add_all(TM,1) && bag.quantity(TM)==count+1
        pockets.replace(before)
        return :reward_pending
      end
      world.instance_variable_set(A::STORE,rows.merge(REWARD=>true).freeze)
    rescue StandardError
      pockets.replace(before)
      return :reward_pending
    end
    :granted
  end

  def self.battle(world:,map:,event:,id:,role:,player:,fight:,heal:,bag:,machine:)
    return :wrong_owner unless (role==:larry || STUDENTS.key?(role)) && owned?(map,event,id,role)
    return :registration_required unless registered?(world)
    leader=role==:larry
    return :wrong_order if leader && !passed?(world)
    return :busy if @engaged
    begin
      @engaged=true
      rows=A.current_state(world)
      receipt=leader ? BADGE : "#{BASE}.clue.#{role}.won.v1"
      return(leader ? claim(world,bag,machine) : :hint) if rows[receipt]==true
      name,type,team=leader ? ["Larry",:PALDEA_QA_LARRY,TEAM] : STUDENTS.fetch(role)
      result=fight.call(type,name,team)
      return :unfinished unless A.current_state(world)==rows
      if result==2
        heal.call
        return :lost_retry
      end
      return :unfinished unless result==1
      purse=player.money
      begin
        player.money=purse+(leader ? 6480 : 4760)
        world.instance_variable_set(A::STORE,rows.merge(receipt=>true).freeze)
      rescue StandardError
        player.money=purse
        return :payout_failed
      end
      leader ? claim(world,bag,machine) : :hint
    ensure
      @engaged=false
    end
  end

  def self.at?(id,event,key,x,y)
    owned?($game_map,event,id,key) && [$game_player.x,$game_player.y]==[x,y] &&
      PaldeaLevinciaStream.adjacent?($game_player,event)
  end

  def self.warp?(id,event,key,x,y)
    return false unless at?(id,event,key,x,y)
    case key
    when :street_gym,:gym_exit,:street_eatery,:eatery_exit then H.briefed?($PokemonGlobal)
    when :court_enter,:court_exit then passed?($PokemonGlobal)
    else false
    end
  end

  def self.role_types(type)
    type==:PALDEA_QA_LARRY ? {1=>[:NORMAL].freeze}.freeze : {}.freeze
  end

  def self.prepare_tm
    B.machine(TM,FLAG,"MT025",:FACADE)
  end

  def self.act(id,event,key,x,y)
    return unless at?(id,event,key,x,y)
    case key
    when :register
      result=apply($PokemonGlobal,$game_map,event,id,key)
      pbMessage("Desafio de Medali: descubra e peça o prato secreto no Treasure Eatery.") if [:registered,:already_registered].include?(result)
    when :menu
      if !registered?($PokemonGlobal)
        pbMessage("Para disputar o desafio, registre-se na recepção do ginásio.")
        return
      end
      answers=MENUS.each_with_index.map do |options,i|
        names=options.map(&:last)+["Cancelar"]
        opt=pbMessage(PROMPTS[i],names,names.length)
        return if opt.nil? || opt<0 || opt>=options.length
        options[opt][0]
      end
      result=apply($PokemonGlobal,$game_map,event,id,key,answers)
      pbMessage(result==:bad_order ? "Esse não é o prato secreto. Você pode tentar novamente." : "Pedido correto! O outro atendente leva você à arena.") if [:passed,:already_passed,:bad_order].include?(result)
    when :larry,*STUDENTS.keys
      type=key==:larry ? :PALDEA_QA_LARRY : :PALDEA_QA_MEDALI_STUDENT
      label=key==:larry ? "Líder de Ginásio" : "Estudante"
      return unless B.register(type,type.to_s,label,0)
      already=badge?($PokemonGlobal)
      result=battle(world:$PokemonGlobal,map:$game_map,event:event,id:id,role:key,player:$player,
        fight:->(type,name,team) {
          B.battle(type,name,team,types:role_types(type))
        },heal:-> { $player.heal_party },bag:$bag,machine:method(:prepare_tm))
      pbMessage("Larry: Você ganhou a Insígnia Normal.") if !already && badge?($PokemonGlobal)
      case result
      when :registration_required then pbMessage("Você ainda precisa se inscrever no desafio de Medali.")
      when :hint then pbMessage(HINTS.fetch(key))
      when :lost_retry then pbMessage("Você pode tentar outra vez quando estiver pronto.")
      when :granted then pbMessage("Recebeu a MT025, Facade.")
      when :reward_pending then pbMessage("A insígnia está registrada. Volte quando tiver espaço para a MT.")
      end
    when :guest,:bird,:stairs,:stand
      pbMessage(HINTS.fetch(key)) if registered?($PokemonGlobal)
    end
  end
end

if defined?(EventHandlers)
  EventHandlers.add(:on_enter_map,:paldea_prepare_medali_tm,proc { |_previous|
    world=$PokemonGlobal
    PaldeaMedali.prepare_tm if world &&
      PaldeaMedali::A.current_state(world)[PaldeaMedali::REWARD]==true
  })
end
