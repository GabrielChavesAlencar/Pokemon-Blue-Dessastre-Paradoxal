# frozen_string_literal: true
require_relative "alola_primary_v01_first_nihilego"

module BlueAlolaV01UlaulaArrival
  P=BlueAlolaV01FirstNihilego
  W=BlueAlolaV01OwnedWild
  X=P::P::X
  L=P::P::L
  A=P::A
  INV=P::INV
  FIELD=:@blue_alola_v01_malie_arrival
  GIFT=:@blue_alola_v01_malie_lycanium
  HOOK=:blue_alola_v01_malie_hau_result
  TYPE=:ALOLAN_USUM_HAU
  Z=:LYCANIUMZ
  LEADS={
    "ROWLET"=>[[:BRIONNE,0,30,1,:TORRENT,[:BUBBLEBEAM,:DISARMINGVOICE],:WATERIUMZ],
               [:FLAREON,0,28,0,:FLASHFIRE,[:FIREFANG,:QUICKATTACK],nil]],
    "LITTEN"=>[[:DARTRIX,0,30,0,:OVERGROW,[:RAZORLEAF,:PLUCK],:GRASSIUMZ],
               [:VAPOREON,0,28,0,:WATERABSORB,[:WATERPULSE,:QUICKATTACK],nil]],
    "POPPLIO"=>[[:TORRACAT,0,30,0,:BLAZE,[:FIREFANG,:BITE],:FIRIUMZ],
                [:LEAFEON,0,28,0,:LEAFGUARD,[:GIGADRAIN,:QUICKATTACK],nil]],
  }.freeze
  OTHERS=[
    [:NOIBAT,0,28,0,:INFILTRATOR,[:WINGATTACK,:BITE],nil],
    [:TAUROS,0,28,0,:INTIMIDATE,[:PURSUIT,:HORNATTACK],nil],
    [:RAICHU,1,29,0,:SURGESURFER,[:ELECTROBALL,:QUICKATTACK,:PSYCHIC],nil],
  ].freeze
  PORTS={
    into_garden:[6006,[94,52],1,[51,33],[51,34],8,"Alola V01: Malie para o jardim",[0,6057,37,61,8,0],2],
    out_garden:[6057,[75,64],1,[37,62],[37,61],2,"Alola V01: Jardim de Malie para a cidade",[0,6006,51,34,2,0],2],
    into_cape:[6006,[94,52],2,[2,7],[3,7],4,"Alola V01: Malie para Outer Cape",[0,6058,25,52,8,0],1],
    out_cape:[6058,[54,54],1,[25,53],[25,52],2,"Alola V01: Outer Cape para Malie",[0,6006,3,7,6,0],1],
  }.freeze
  NPCS={
    hau:[6006,[94,52],3,[55,42],[55,43],8,"Alola V01: Hau na chegada de Malie","NPC_USUM_Hau"],
    kukui:[6057,[75,64],2,[50,27],[50,28],8,"Alola V01: Kukui no jardim de Malie","AlolaV01KukuiKanto"],
  }.freeze
  class << self
    attr_reader :outcome
    def active?; !!@active; end
    def say(line); pbMessage(line.dup); end
    def ask(line); pbConfirmMessage(line); end
    def state
      return nil unless P.ulaula_requested?
      n=$PokemonGlobal.instance_variable_get(FIELD)
      n=0 if n.nil?
      n if (0..3).include?(n)
    end
    def update(n); $PokemonGlobal.instance_variable_set(FIELD,n); end
    def route10_requested?; state==3; end

    def ready?
      [6006,6057,6058].all? { |i| File.file?("Data/Map#{i}.rxdata") }
    end
    def board
      return :blocked unless state==0 && P.state==3 && P.owns_wicke? && ready? && $scene.is_a?(Scene_Map) &&
        !$game_temp.player_transferring && !$PokemonGlobal.surfing
      return :declined unless ask("Wicke: Tudo pronto para o barco para Ula'ula?")
      return :blocked unless P.owns_wicke? && state==0
      say("Hau e você embarcam para Malie City, em Ula'ula.")
      update(1)
      pbFadeOutIn do
        $game_temp.player_new_map_id=6006
        $game_temp.player_new_x=82
        $game_temp.player_new_y=47
        $game_temp.player_new_direction=8
        $scene.transfer_player
        $game_map.autoplay
        $game_map.refresh
      end
      A.need(A.position==[6006,82,47] && state==1,"Aether ferry reached the wrong island or dock")
      :boarded
    end

    def crossing?(key)
      *args,dest,minimum=PORTS.fetch(key)
      n=state
      return false unless n && n>=minimum && ready? && !$PokemonGlobal.surfing
      e=X.actor(*args)
      e && e.opacity==0 && e.character_name.empty? &&
        L.exact_commands?(e.list,[111,201,412,0],[[12,"BlueAlolaV01UlaulaArrival.#{key}?"],dest,[],[]])
    end
    def into_garden?; crossing?(:into_garden); end
    def out_garden?; crossing?(:out_garden); end
    def into_cape?; crossing?(:into_cape); end
    def out_cape?; crossing?(:out_cape); end
    def owns?(key)
      *args,graphic=NPCS.fetch(key)
      e=X.actor(*args)
      e && e.character_name==graphic &&
        L.exact_commands?(e.list,[355,0],[["BlueAlolaV01UlaulaArrival.#{key}"],[]])
    end

    def source_team(starter)
      return nil unless LEADS.key?(starter)
      [*LEADS[starter],*OTHERS].map do |spec|
        row=spec.dup
        row[5]=row[5].map { |i| i==:PURSUIT && !GameData::Move.exists?(i) ? :PAYBACK : i }
        row
      end
    end

    def hau
      @outcome=:blocked
      n=state
      return unless n && n>=1 && owns?(:hau)
      @outcome=(n==1 ? challenge : award_hau)
    end

    def challenge
      armed=false
      return :unavailable unless state==1 && owns?(:hau) && !active? && !$DEBUG && !$PokemonGlobal.partner &&
        $player.able_party.any? && $game_temp.battle_rules.empty? && !BattleCreationHelperMethods.skip_battle?
      return :missing_catalog unless GameData::TrainerType.exists?(TYPE)
      old=BlueAlolaV01Route5Story.state
      roster=source_team(old && old["starter"])
      foes=roster&.map { |r| W.build(r) }
      return :missing_catalog unless foes && foes.none?(&:nil?)
      say("Hau: Ula'ula é enorme! Vamos batalhar antes de procurar o professor Kukui?")
      return :declined unless ask("Batalhar com Hau em Malie?")
      npc=NPCTrainer.new("Hau",TYPE,0)
      npc.party=foes
      npc.lose_text="Essa viagem já valeu a pena!"
      @active=armed=true
      witness=nil
      EventHandlers.add(:on_end_battle,HOOK,proc { |d,can_lose| witness=[d,can_lose] })
      setBattleRule("single","canlose","cannotrun","outcomevar",-1)
      d=TrainerBattle.start_core(npc)
      A.need(witness==[d,true] && owns?(:hau) && state==1,"Malie Hau result owner mismatch")
      return :retry if d==2
      A.need(d==1,"Malie Hau path not won in native battle")
      update(2)
      say("Hau: Vamos achar o professor Kukui no jardim. Tenho algo para te dar também.")
      :won
    ensure
      if armed
        EventHandlers.remove(:on_end_battle,HOOK)
        $game_temp.clear_battle_rules
        @active=false
      end
    end

    def award_hau
      return :already_awarded if $PokemonGlobal.instance_variable_get(GIFT)==Z
      return :missing_catalog unless GameData::Item.exists?(Z) && GameData::Item.get(Z).has_flag?("ZCrystal")
      old=INV.inventory
      unless old.fetch(Z,0)>0 || ($bag.can_add?(Z,1) && $bag.add(Z,1))
        A.need(INV.inventory==old,"Hau's deferred crystal altered other items")
        say("Hau: A gente se encontra no jardim. Quando tiver espaço, pegue o Lycanium Z comigo.")
        return :bag_full
      end
      $PokemonGlobal.instance_variable_set(GIFT,Z)
      say("Hau: Este Lycanium Z é para o seu Lycanroc. Agora vamos ao jardim!")
      :awarded
    end

    def kukui
      @outcome=:blocked
      n=state
      return unless n && n>=2 && owns?(:kukui)
      if n==3
        if defined?(BlueAlolaV01MalieGuzma) && BlueAlolaV01MalieGuzma.ready_for_return?
          return @outcome=BlueAlolaV01MalieGuzma.kukui
        end
        return @outcome=:already_guided
      end
      say("Kukui: Seu próximo desafio é no Observatório Hokulani. Pegue o ônibus na Rota 10.")
      say("Kukui: Lillie está na cidade procurando um livro na biblioteca de Malie.")
      update(3)
      @outcome=:guided
    end
  end
end
