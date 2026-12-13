# frozen_string_literal: true
require_relative "alola_primary_v01_aether_approach"

module BlueAlolaV01AetherHouse
  P=BlueAlolaV01AetherApproach
  X=P::X
  L=P::L
  A=P::T::A
  INV=P::T::INV
  MAP=6103
  FIELD=:@blue_alola_v01_aether_house
  STEP=:blue_alola_v01_aether_house_step
  HOOK=:blue_alola_v01_aether_house_hunter
  TYPE=:ALOLAN_USUM_PRESCHOOLER_BOY
  PORTS={
    into_house:[6067,[50,42],2,[36,16],[36,17],8,"Alola V01: Porta frontal de Aether House",[0,6103,13,14,8,0]],
    out_house:[6103,[26,35],1,[13,15],[13,14],2,"Alola V01: Aether House para o pátio",[0,6067,36,17,2,0]],
    into_playroom:[6103,[26,35],2,[5,4],[5,5],8,"Alola V01: Recepção para brinquedoteca",[0,6103,13,33,8,0]],
    out_playroom:[6103,[26,35],3,[13,34],[13,33],2,"Alola V01: Brinquedoteca para recepção",[0,6103,5,5,2,0]],
  }.freeze
  ACTORS={
    hunter:[4,[13,11],[13,12],8,"Hunter na Aether House","NPC_B2W2_Preschooler_Boy"],
    hau:[5,[14,10],[14,11],8,"Hau na recepção da Aether House","NPC_USUM_Hau"],
    headmaster:[6,[14,6],[14,7],8,"Oranguru diretor","Followers/ORANGURU"],
    acerola:[7,[13,8],[13,9],8,"Acerola na recepção","NPC 28"],
  }.freeze
  class << self
    attr_reader :outcome
    def active?; !!@active; end
    def say(line); pbMessage(line.dup); end
    def ask; pbConfirmMessage("Batalhar com Hunter?"); end
    def ready?; P.ready? && File.file?("Data/Map#{MAP}.rxdata"); end
    def state
      return nil unless ready?
      n=$PokemonGlobal.instance_variable_get(FIELD)
      n=0 if n.nil?
      n if (0..3).include?(n)
    end
    def set(n); $PokemonGlobal.instance_variable_set(FIELD,n); end
    def captain_advised?; state==3; end
    def inside?; $game_map && $game_map.map_id==MAP && [$game_map.width,$game_map.height]==[26,35]; end

    def port?(key)
      s=state
      return false unless s && (![:into_playroom,:out_playroom].include?(key) || s>=2)
      *args,to=PORTS.fetch(key)
      e=X.actor(*args)
      e && e.opacity==0 && e.character_name.empty? &&
        L.exact_commands?(e.list,[111,201,412,0],[[12,"BlueAlolaV01AetherHouse.#{key}?"],to,[],[]])
    end
    def into_house?; port?(:into_house); end
    def out_house?; port?(:out_house); end
    def into_playroom?; port?(:into_playroom); end
    def out_playroom?; port?(:out_playroom); end
    def live_actor(k)
      return nil unless inside?
      i,xy,_,_,name,sprite=ACTORS.fetch(k)
      e=$game_map.events[i]
      e if e && [e.x,e.y]==xy && e.name=="Alola V01: "+name && e.character_name==sprite && e.trigger==0 &&
        L.exact_commands?(e.list,[355,0],[["BlueAlolaV01AetherHouse.#{k}"],[]])
    end
    def owns?(k)
      i,xy,st,face,name,*_=ACTORS.fetch(k)
      e=X.actor(MAP,[26,35],i,xy,st,face,"Alola V01: "+name)
      e && e.equal?(live_actor(k))
    end
    def intro
      return :blocked unless state==0 && live_actor(:hau) && live_actor(:hunter)
      say("Hau: Esta é a Aether House. Vim com você procurar a capitã.")
      say("Hunter: Quem são vocês? Primeiro quero uma batalha de Pokémon!")
      set(1)
      :introduced
    end
    def check_entry
      return unless inside? && state==0 && $game_player && $scene.is_a?(Scene_Map) &&
        (11..15).cover?($game_player.x) && (12..14).cover?($game_player.y) &&
        !$game_temp.player_transferring && !pbMapInterpreterRunning?
      @outcome=intro
    end
    def hau
      @outcome=:blocked
      return unless state && owns?(:hau)
      @outcome=state==0 ? intro : :already_joined
    end
    def headmaster
      @outcome=:blocked
      return unless state && owns?(:headmaster)
      say("Oranguru observa as crianças em silêncio, do fundo da recepção.")
      @outcome=:welcomed
    end
    def acerola
      @outcome=:blocked
      return unless state && state>=2 && owns?(:acerola)
      return @outcome=:already_advised if captain_advised?
      say("Acerola: Sou a capitã. O Oranguru cuida da casa, das crianças e dos Pokémon.")
      say("Acerola: Minha prova é no antigo mercado da Rota 14, ao sul de Tapu Village.")
      set(3)
      @outcome=:advised
    end

    def hunter; @outcome=fight; end
    def fight
      armed=false
      s=state
      return :blocked unless s && s>=1 && owns?(:hunter)
      return :already_won if s>=2
      return :unavailable if active? || $DEBUG || $PokemonGlobal.partner || $player.able_party.empty? ||
        !$game_temp.battle_rules.empty? || BattleCreationHelperMethods.skip_battle?
      return :missing_catalog unless GameData::Species.exists?(:ELEKID)
      unless GameData::TrainerType.exists?(TYPE)
        return :missing_catalog unless pbResolveBitmap("Graphics/Trainers/#{TYPE}")
        GameData::TrainerType.register(id:TYPE,real_name:"Pré-escolar",gender:0,base_money:12,skill_level:30)
      end
      return :declined unless ask
      npc=NPCTrainer.new("Hunter",TYPE,0)
      pk=Pokemon.new(:ELEKID,32)
      pk.gender=0
      npc.party=[pk]
      npc.lose_text="Você sabe mesmo lutar!"
      armed=@active=true
      witness=nil
      EventHandlers.add(:on_end_battle,HOOK,proc { |d,can_lose| witness=[d,can_lose] })
      setBattleRule("single","canlose","cannotrun","outcomevar",-1)
      d=TrainerBattle.start_core(npc)
      A.need(witness==[d,true] && state==1 && owns?(:hunter),"Hunter native result lost owner")
      return :retry if d==2
      A.need(d==1,"Hunter battle not beaten")
      set(2)
      $game_self_switches[[MAP,7,"B"]]=true
      $game_map.need_refresh=true
      say("Hunter: Tudo bem, podem entrar. Acerola quer falar com vocês!")
      :won
    ensure
      if armed
        EventHandlers.remove(:on_end_battle,HOOK)
        $game_temp.clear_battle_rules
        @active=false
      end
    end
    def install!
      EventHandlers.add(:on_player_step_taken_can_transfer,STEP,proc { |handled| check_entry unless handled[0] })
      true
    end
  end
end
