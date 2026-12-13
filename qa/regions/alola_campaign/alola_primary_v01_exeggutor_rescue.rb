# frozen_string_literal: true
require_relative "alola_primary_v01_exeggutor_ferry"
module BlueAlolaV01ExeggutorRescue
  F=BlueAlolaV01ExeggutorFerry
  X=F::X
  L=F::L
  A=F::A
  FIELD=:@blue_alola_v01_exeggutor_rescue
  HOOK=:blue_alola_v01_exeggutor_pinsir_result
  ACTORS={
    shore:[3,[41,34],[41,35],"Exeggutor ameaçado na orla",42],
    trail:[4,[32,31],[32,32],"Exeggutor ameaçado na trilha",42],
    ridge:[5,[23,24],[23,25],"Exeggutor ameaçado no rochedo",43],
  }.freeze
  class << self
    attr_reader :outcome,:battle_key
    def active?; !!@battle_key; end
    def say(line); pbMessage(line.dup); end
    def state
      return nil unless F.briefed?
      r=$PokemonGlobal.instance_variable_get(FIELD) || []
      r if r.is_a?(Array) && r==r.uniq && (r-ACTORS.keys).empty?
    end
    def cleared?; state && state.size==ACTORS.size; end
    def owns?(tag)
      i,xy,st,label,_=ACTORS.fetch(tag)
      e=X.actor(6078,[52,43],i,xy,st,8,"Alola V01: "+label)
      e && e.character_name=="Followers/EXEGGUTOR_1" &&
        L.exact_commands?(e.list,[355,0],[["BlueAlolaV01ExeggutorRescue.interact(:#{tag})"],[]])
    end
    def interact(tag)
      armed=false
      @outcome=:blocked
      r=state
      return unless r && ACTORS.key?(tag) && owns?(tag)
      if r.include?(tag)
        say("O Exeggutor se acalmou.")
        return @outcome=:already_helped
      end
      return @outcome=:unavailable if active? || $DEBUG || $PokemonGlobal.partner || $player.able_party.empty? ||
        !$game_temp.battle_rules.empty? || BattleCreationHelperMethods.skip_battle?
      level=ACTORS.fetch(tag).last
      moves=[:XSCISSOR,:SUBMISSION,:STORMTHROW,level==42 ? :SWORDSDANCE : :THRASH]
      return @outcome=:missing_catalog unless GameData::Species.exists?(:PINSIR) &&
        moves.all? { |k| GameData::Move.exists?(k) }
      p=Pokemon.new(:PINSIR,level)
      p.moves=moves.map { |m| Pokemon::Move.new(m) }
      p.item=nil
      say("Um Pinsir estava agarrado ao Exeggutor!")
      @battle_key=tag
      armed=true
      stamp=nil
      EventHandlers.add(:on_end_battle,HOOK,proc { |d,can_lose| stamp=[d,can_lose] })
      setBattleRule("single","canlose","nososbattle","outcomevar",-1)
      result=WildBattle.start_core(p)
      A.need(stamp==[result,true] && owns?(tag) && state==r,"Pinsir battle lost its event identity")
      return @outcome=:retry if [2,3].include?(result)
      A.need([1,4].include?(result),"Pinsir rescue did not earn a wild win or capture")
      $PokemonGlobal.instance_variable_set(FIELD,r+[tag])
      say("Lillie: Eles se acalmaram. O Exeggutor mais alto deve conseguir nos ajudar a subir.") if cleared?
      @outcome=(result==4 ? :caught : :won)
    ensure
      if armed
        EventHandlers.remove(:on_end_battle,HOOK)
        $game_temp.clear_battle_rules
        @battle_key=nil
      end
    end
  end
end
