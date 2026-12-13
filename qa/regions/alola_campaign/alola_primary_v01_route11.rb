# frozen_string_literal: true
require_relative "alola_primary_v01_malie_guzma"

module BlueAlolaV01Route11
  P=BlueAlolaV01MalieGuzma
  A=P::A
  X=P::X
  L=P::L
  INV=P::INV
  MAP=6020
  FIELD=:@blue_alola_v01_route11_trainer_wins
  TYPES={COOLCOUPLE:["Irmãos atletas",56],ALOLAN_USUM_PRESCHOOLER_BOY:["Pré-escolar",12],BLACKBELT:["Faixa-preta",32]}.freeze
  TM74=:ALOLA_USUM_TM74
  TM66=:ALOLA_USUM_TM66
  HOOK=:blue_alola_v01_route11_trainer_result
  PORTS={
    into_route:[6006,[94,52],7,[19,51],[19,50],2,"Alola V01: Malie para Rota 11",[0,6020,6,1,8,0]],
    out_route:[6020,[56,22],1,[6,0],[6,1],8,"Alola V01: Rota 11 para Malie",[0,6006,19,50,8,0]],
  }.freeze
  ACTORS={
    heal:[2,[6,2],[6,3],8,"Guia da trilha de bambus","NPC 01"],
    siblings:[3,[13,6],[13,7],8,"Irmãos Alyssa e Sho","NPC 13"],
    hayden:[4,[23,11],[22,11],6,"Pré-escolar Hayden","NPC_B2W2_Preschooler_Boy"],
    alvaro:[5,[38,10],[39,10],4,"Faixa-preta Alvaro","trainer_BLACKBELT"],
    clayton:[6,[49,11],[49,12],8,"Faixa-preta Clayton","trainer_BLACKBELT"],
    end_guide:[7,[53,15],[53,16],8,"Guia do portão da Rota 12","NPC 01"],
  }.freeze
  TRAINERS={
    siblings:["Alyssa e Sho",:COOLCOUPLE,[:WHIMSICOTT,28,0],[:LILLIGANT,28,1]],
    hayden:["Hayden",:ALOLAN_USUM_PRESCHOOLER_BOY,[:DEDENNE,28,0]],
    alvaro:["Alvaro",:BLACKBELT,[:BEWEAR,30,0]],
    clayton:["Clayton",:BLACKBELT,[:HARIYAMA,30,0]],
  }.freeze
  ITEMS={
    8=>[:BIGMUSHROOM,[3,9],[3,10],8,false],
    9=>[:STARDUST,[11,10],[11,11],8,true],
    10=>[:STARDUST,[44,13],[43,13],6,true],
    11=>[TM74,[26,12],[26,13],8,false],
    12=>[:TINYMUSHROOM,[29,8],[29,9],8,false],
    13=>[:STARPIECE,[30,7],[30,8],8,true],
    14=>[:QUICKBALL,[50,7],[50,8],8,false],
    15=>[:BIGMUSHROOM,[48,15],[48,14],2,false],
  }.freeze
  class << self
    attr_reader :outcome,:active
    def say(line); pbMessage(line.dup); end
    def ask(prompt); pbConfirmMessage(prompt); end
    def ready?
      P.route11_ready? && File.file?("Data/Map#{MAP}.rxdata") && !$PokemonGlobal.surfing
    end
    def state
      return nil unless ready?
      d=$PokemonGlobal.instance_variable_get(FIELD)
      d={} if d.nil?
      d if d.is_a?(Hash) && (d.keys-TRAINERS.keys-[:payback]).empty? && d.values.all? { |v| v==true }
    end
    def set(k); $PokemonGlobal.instance_variable_set(FIELD,state.merge(k=>true)); end

    def port?(key)
      return false unless ready?
      *args,dest=PORTS.fetch(key)
      e=X.actor(*args)
      e && e.opacity==0 && e.character_name.empty? &&
        L.exact_commands?(e.list,[111,201,412,0],[[12,"BlueAlolaV01Route11.#{key}?"],dest,[],[]])
    end
    def into_route?; port?(:into_route); end
    def out_route?; port?(:out_route); end
    def owns?(key)
      i,xy,at,dir,name,sprite=ACTORS.fetch(key)
      e=X.actor(MAP,[56,22],i,xy,at,dir,"Alola V01: "+name)
      e && e.character_name==sprite && L.exact_commands?(e.list,[355,0],[["BlueAlolaV01Route11.#{key}"],[]])
    end
    def pokemon_center_heal
      last=$PokemonGlobal.pokecenterMapId
      $player.party.each(&:heal)
      A.need($PokemonGlobal.pokecenterMapId==last,"Route 11 guide replaced the blackout center")
      say("Guia: Sua equipe está pronta. Boa caminhada!")
    end
    def heal
      @outcome=:blocked
      return unless state && owns?(:heal)
      return @outcome=:declined unless ask("Quer que eu cure sua equipe?")
      pokemon_center_heal
      @outcome=:healed
    end
    def end_guide
      @outcome=:blocked
      return unless state && owns?(:end_guide)
      if defined?(BlueAlolaV01MudsdaleTrail) && BlueAlolaV01MudsdaleTrail.route12_ready?
        say("Guia: Com Electrium Z, você pode seguir para a Rota 12.")
        @outcome=:ready
      else
        say("Guia: Espere aqui; a passagem para a Rota 12 ainda está fechada.")
        @outcome=:sealed
      end
    end

    def prepare_catalog!
      {TM74=>["TM74 (Gyro Ball)",:GYROBALL],TM66=>["TM66 (Payback)",:PAYBACK]}.all? do |id,(name,move)|
        next false unless GameData::Move.exists?(move)
        unless GameData::Item.exists?(id)
          GameData::Item.register(id:id,real_name:name,real_name_plural:name,pocket:4,price:0,
            field_use:3,move:move,description:"Máquina técnica de Alola.")
        end
        GameData::Item.get(id).move==move
      end
    end
    def pickup?(id,item)
      return false unless state && ITEMS.key?(id)
      key,xy,pos,face,hidden=ITEMS.fetch(id)
      return false unless key==item && prepare_catalog! && GameData::Item.exists?(item)
      e=X.actor(MAP,[56,22],id,xy,pos,face,"Alola V01: Rota 11 #{item}")
      return false unless e && e.character_name==(hidden ? "" : "AlolaV01ItemBallKanto") &&
        L.exact_commands?(e.list,[111,123,412,0],[[12,"BlueAlolaV01Route11.pickup?(#{id},:#{item})"],["A",0],[],[]])
      pbItemBall(item)
    end

    def start_trainer(key)
      armed=false
      d=state
      return :blocked unless d && owns?(key) && !active && !$DEBUG && !$PokemonGlobal.partner &&
        $game_temp.battle_rules.empty? && !BattleCreationHelperMethods.skip_battle?
      return key==:alvaro ? award_payback : :already_won if d[key]
      name,type,*spec=TRAINERS.fetch(key)
      return :not_enough_pokemon if $player.able_party.length<spec.length
      return :missing_catalog unless spec.all? { |sp,_,_| GameData::Species.exists?(sp) }
      unless GameData::TrainerType.exists?(type)
        return :missing_catalog unless pbResolveBitmap("Graphics/Trainers/#{type}")
        role,pay=TYPES.fetch(type)
        GameData::TrainerType.register(id:type,real_name:role,base_money:pay,skill_level:40)
      end
      return :declined unless ask("Batalhar com #{name}?")
      npc=NPCTrainer.new(name,type,0)
      npc.party=spec.map do |sp,l,g|
        p=Pokemon.new(sp,l)
        p.gender=g
        p
      end
      npc.lose_text="Boa batalha na trilha!"
      armed=true
      @active=key
      witness=nil
      EventHandlers.add(:on_end_battle,HOOK,proc { |res,can_lose| witness=[res,can_lose] })
      setBattleRule(spec.length==2 ? "double" : "single","canlose","cannotrun","outcomevar",-1)
      result=TrainerBattle.start_core(npc)
      A.need(witness==[result,true] && owns?(key) && state==d,"Route 11 trainer result mismatch")
      return :retry if result==2
      A.need(result==1,"Route 11 trainer was not defeated")
      set(key)
      key==:alvaro ? award_payback : :won
    ensure
      if armed
        EventHandlers.remove(:on_end_battle,HOOK)
        $game_temp.clear_battle_rules
        @active=nil
      end
    end
    def award_payback
      return :already_won if state[:payback]
      return :missing_catalog unless prepare_catalog!
      old=INV.inventory
      return :bag_full unless $bag.has?(TM66) || ($bag.can_add?(TM66,1) && $bag.add(TM66,1))
      A.need(INV.inventory==old.merge(TM66=>[1,old.fetch(TM66,0)].max),"TM66 awarded twice")
      say("Alvaro: Este TM ensina Payback.")
      set(:payback)
      :won
    end
    %i[siblings hayden alvaro clayton].each do |k|
      define_method(k) { @outcome=start_trainer(k) }
    end
  end
end
