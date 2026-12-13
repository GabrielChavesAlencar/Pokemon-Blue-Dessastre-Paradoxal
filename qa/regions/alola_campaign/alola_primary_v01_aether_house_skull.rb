# frozen_string_literal: true
require_relative "alola_primary_v01_aether_house"

module BlueAlolaV01AetherHouseSkull
  P=BlueAlolaV01AetherHouse
  X=P::X
  L=P::L
  A=P::A
  INV=P::INV
  MAP=6067
  FIELD=:@blue_alola_v01_aether_house_skull
  STEP=:blue_alola_v01_aether_skull_step
  HOOK=:blue_alola_v01_aether_skull_result
  TYPE=:ALOLAN_USUM_SKULL_GRUNT_MAN
  GIFT=:LUXURYBALL
  ACTORS={
    skull:[3,[37,18],[37,19],8,"Recruta da Team Skull diante de Aether House","NPC_USUM_Skull_Grunt_Man"],
    lillie:[4,[35,18],[35,19],8,"Lillie no pátio de Aether House","AlolaV01LillieKanto"],
  }.freeze
  class << self
    attr_reader :outcome
    def active?; !!@active; end
    def say(line); pbMessage(line.dup); end
    def ask; pbConfirmMessage("Defender Lillie e enfrentar a Team Skull?"); end
    def state
      return nil unless P.captain_advised?
      n=$PokemonGlobal.instance_variable_get(FIELD)
      n=0 if n.nil?
      n if (0..3).include?(n)
    end
    def set(n); $PokemonGlobal.instance_variable_set(FIELD,n); end
    def route14_ready?; state && state>=2; end
    def courtyard?; $game_map && $game_map.map_id==MAP && [$game_map.width,$game_map.height]==[50,42]; end
    def owns?(key)
      id,xy,at,d,label,sprite=ACTORS.fetch(key)
      e=X.actor(MAP,[50,42],id,xy,at,d,"Alola V01: "+label)
      e && e.character_name==sprite && L.exact_commands?(e.list,[355,0],[["BlueAlolaV01AetherHouseSkull.#{key}"],[]])
    end
    def intro
      return :blocked unless state==0 && courtyard?
      cast_owned=ACTORS.all? do |_,(id,xy,_,_,label,_)|
        e=$game_map.events[id]
        e && [e.x,e.y]==xy && e.name=="Alola V01: "+label
      end
      return :blocked unless cast_owned
      ACTORS.each_value { |id,*_| $game_self_switches[[MAP,id,"B"]]=true }
      $game_map.need_refresh=true
      set(1)
      say("Recruta: Ei, garota! Mostre o que tem escondido nessa bolsa.")
      say("Lillie: Não! Fique longe da minha bolsa.")
      :confrontation
    end
    def approach
      return unless courtyard? && state==0 && $game_player && $scene.is_a?(Scene_Map) &&
        (32..41).cover?($game_player.x) && (16..21).cover?($game_player.y) &&
        !$game_temp.player_transferring && !pbMapInterpreterRunning?
      @outcome=intro
    end
    def skull; @outcome=fight; end
    def fight
      armed=false
      return :blocked unless state==1 && owns?(:skull) && !active? && !$DEBUG && !$PokemonGlobal.partner &&
        $player.able_party.any? && $game_temp.battle_rules.empty? && !BattleCreationHelperMethods.skip_battle?
      return :missing_catalog unless GameData::Species.exists?(:DROWZEE)
      unless GameData::TrainerType.exists?(TYPE)
        return :missing_catalog unless pbResolveBitmap("Graphics/Trainers/#{TYPE}")
        GameData::TrainerType.register(id:TYPE,real_name:"Recruta da Team Skull",gender:0,base_money:32,skill_level:45)
      end
      return :declined unless ask
      tr=NPCTrainer.new("Recruta",TYPE,0)
      pk=Pokemon.new(:DROWZEE,33)
      pk.gender=0
      tr.party=[pk]
      tr.lose_text="Tá bom, eu vou embora!"
      @active=armed=true
      witness=nil
      EventHandlers.add(:on_end_battle,HOOK,proc { |d,can_lose| witness=[d,can_lose] })
      setBattleRule("single","canlose","cannotrun","outcomevar",-1)
      d=TrainerBattle.start_core(tr)
      A.need(witness==[d,true] && state==1 && owns?(:skull),"Aether pátio Skull battle lost the owning actor")
      return :retry if d==2
      A.need(d==1,"Aether pátio Skull was not defeated")
      set(2)
      $game_self_switches[[MAP,3,"A"]]=true
      $game_map.need_refresh=true
      say("Recruta: Já entendi, não vou mexer mais com vocês.")
      :won
    ensure
      if armed
        EventHandlers.remove(:on_end_battle,HOOK)
        $game_temp.clear_battle_rules
        @active=false
      end
    end
    def lillie
      @outcome=:blocked
      n=state
      return unless n && n>=1 && owns?(:lillie)
      return @outcome=:still_in_danger if n==1
      return @outcome=:already_given if n==3
      return @outcome=:missing_catalog unless GameData::Item.exists?(GIFT)
      old=INV.inventory
      unless $bag.can_add?(GIFT,5) && $bag.add(GIFT,5)
        A.need(INV.inventory==old,"full bag caused a partial Luxury Ball gift")
        say("Lillie: Guardo as cinco Luxury Balls até você ter espaço. Pode seguir para a Rota 14.")
        return @outcome=:bag_full
      end
      A.need(INV.inventory==old.merge(GIFT=>old.fetch(GIFT,0)+5),"Lillie awarded incorrect number of Luxury Balls")
      set(3)
      say("Lillie: Obrigada por defender Nebby. Leve estas cinco Luxury Balls.")
      @outcome=:given
    end
    def install!
      EventHandlers.add(:on_player_step_taken_can_transfer,STEP,proc { |handled| approach unless handled[0] })
      true
    end
  end
end
