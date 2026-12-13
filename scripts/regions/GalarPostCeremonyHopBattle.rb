# Later R03 Hop is a genuine opponent, distinct from the Hotel companion.
# This adapter is dormant until an exact Galar candidate binds signed pages.
module BlueGalarPostCeremonyHopBattle
  TYPE=:BLUE_GALAR_MOTOSTOKE_R03_HOP
  TEAM={0=>:SOBBLE,1=>:GROOKEY,2=>:SCORBUNNY}.transform_values do |species|
    [[:WOOLOO,11],[:ROOKIDEE,12],[species,14]].map(&:freeze).freeze
  end.freeze

  def self.activate!(pin:,exact_contact:,actual_roster:)
    return false if @stage || !defined?(EventHandlers) || !pin.is_a?(String) ||
      !pin.match?(/\A[a-f0-9]{64}\z/) || ![exact_contact,actual_roster].all?{|fn|fn.is_a?(Proc)}
    @stage=BattleContact.new(pin,exact_contact,actual_roster)
    EventHandlers.add(:on_start_battle,:blue_galar_motostoke_r03_hop,proc{@stage&.on_start})
    EventHandlers.add(:on_end_battle,:blue_galar_motostoke_r03_hop,proc{|result,can_lose|@stage&.on_end(result,can_lose)})
    true
  end
  def self.play(*args)
    @stage&.play(*args)
  end

  class BattleContact
    def initialize(pin,contact,roster)
      @pin=pin.dup.freeze
      @contact,@native_roster=contact,roster
    end

    def play(type,name,version,expected,player,interpreter)
      return nil if @live || type!=TYPE || name!="Hop" || TEAM.fetch(version,nil)!=expected ||
        !$game_temp || $game_temp.in_battle || $game_temp.waiting_trainer || !$game_temp.battle_rules.empty? ||
        !$PokemonGlobal || $PokemonGlobal.partner || !signed?(player,interpreter)
      profile=GameData::Trainer.try_get(TYPE,"Hop",version)
      expected_with_form=expected.map{|p|[p[0],p[1],0]}
      return nil unless profile && profile.pokemon.map{|p|[p[:species],p[:level],p[:form].to_i]}==expected_with_form
      source=$game_map
      mark={player:player,source:source,interpreter:interpreter,expected:expected_with_form,version:version,
            starts:0,ends:0,win:false,invalid:false}
      @live=mark
      armed=true
      setBattleRule("cannotRun","outcomeVar",0)
      setBattleRule("noDynamax",:All) if defined?(Settings::NO_DYNAMAX)
      ended=TrainerBattle.start([TYPE,"Hop",version])
      return nil unless ended==true && !mark[:invalid] &&
        mark.values_at(:starts,:ends,:result,:can_lose)==[1,1,1,false] &&
        source.equal?($game_map) && signed?(player,interpreter)
      {result:1,role: :opponent_not_ally,team:expected,player:player}.freeze
    ensure
      if armed
        @live=nil
        $game_temp.clear_battle_rules if $game_temp
      end
    end

    def on_start
      mark=@live
      return unless mark
      mark[:starts]+=1
      valid=mark[:source].equal?($game_map) && mark[:player].equal?($player) &&
        signed?(mark[:player],mark[:interpreter]) && !$PokemonGlobal.partner &&
        @native_roster.call(TYPE,"Hop",mark[:version],mark[:expected],mark[:player])==true
      mark[:invalid]=true unless valid
    end

    def on_end(result,can_lose)
      mark=@live
      return unless mark
      mark[:ends]+=1
      mark[:result]=result
      mark[:can_lose]=can_lose
      mark[:invalid]=true unless result.is_a?(Integer) && result==1 && can_lose==false &&
        mark[:source].equal?($game_map) && signed?(mark[:player],mark[:interpreter])
    end

    private
    def signed?(player,i)
      player.equal?($player)&&$game_map&&$game_map.map_id==7002 &&
        $game_system&&i&&i.equal?($game_system.map_interpreter)&&i.running?&&
        @contact.call(i,player,@pin)==true
    end
  end
  private_constant :BattleContact
end
