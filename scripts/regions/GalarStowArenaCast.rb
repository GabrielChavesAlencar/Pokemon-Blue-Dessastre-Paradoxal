# Live Action boundary for the shared, signed Stow arena.
# Does not install a gym, create a badge or start combat on require.
module BlueGalarStowArenaCast
  PARTY={
    sword:[[:HITMONTOP,0,34],[:PANGORO,0,34],[:SIRFETCHD,0,35],[:MACHAMP,0,36]],
    shield:[[:YAMASK,1,34],[:MIMIKYU,0,34],[:CURSOLA,0,35],[:GENGAR,0,36]]
  }.transform_values{|v|v.map(&:freeze).freeze}.freeze
  ACE={sword: :MACHAMP,shield: :GENGAR}.freeze
  ACTOR=7558
  def self.prepare(story:,edition:,owner:,attest:,armed:,battle:,battle_result:,award:)
    return nil unless PARTY.key?(edition)&&story.respond_to?(:arena_status)&&story.respond_to?(:contact)&&
      [owner,attest,armed,battle,battle_result,award].all?{|f|f.is_a?(Proc)}
    Host.new(story,edition,owner,attest,armed,battle,battle_result,award)
  end
  def self.publish!(x)
    return false unless !@active&&x.is_a?(Host)
    @active=x
    true
  end
  def self.interact!(i);@active ? @active.interact!(i) : :blocked;end

  class Host
    def initialize(story,edition,owner,attest,armed,battle,witness,award)
      @story,@edition,@owner,@attest,@armed,@battle,@witness,@award=story,edition,owner,attest,armed,battle,witness,award
    end
    def interact!(i)
      return :blocked if @busy||!physical?(i)
      o=@owner.call
      s=@story.arena_status
      return :blocked unless owner?(o)&&s&&s[:edition]==@edition&&s[:mission_done]&&!s[:badge]
      @busy=true
      begin
        if !s[:leader_won]
          rows=PARTY.fetch(@edition)
          ace=ACE.fetch(@edition)
          res=@battle.call(s[:leader],rows,ace,i)
          return :retry unless @witness.call(res,s[:leader],rows,ace,o)==true&&same?(o,@owner.call)&&physical?(i)&&
            @story.arena_status==s
          return :blocked unless @story.contact(:leader_win,{result:1,leader:s[:leader],native:res,interpreter:i}.freeze)
        end
        s=@story.arena_status
        return :blocked unless s&&s[:leader_won]&&!s[:badge]&&same?(o,@owner.call)&&physical?(i)
        out=@award.call(s[:badge_item],s[:reward],i)
        return :reward_pending unless out.is_a?(Hash)&&out.values_at(:badge,:reward,:complete)==
          [s[:badge_item],s[:reward],true]&&same?(o,@owner.call)&&physical?(i)
        @story.contact(:badge_reward,out)==true ? :complete : :reward_pending
      ensure
        @busy=false
      end
    end
    private
    def same?(a,b);owner?(b)&&a[0].equal?(b[0])&&a[1].equal?(b[1])&&a[2,2]==b[2,2];end
    def owner?(a);a.is_a?(Array)&&a.size==4&&a[0]&&a[1]&&a[0].equal?($PokemonGlobal)&&a[1].equal?($player)&&a[2]==$player.id;end
    def physical?(i)
      return false unless @armed.call==true&&$game_map&&$game_player&&$game_system&&$game_temp&&
        !$game_temp.in_battle&&!$game_temp.player_transferring&&i&&i.equal?($game_system.map_interpreter)&&i.running?&&
        [$game_player.x,$game_player.y,$game_player.direction]==[17,11,8]
      e=$game_map.events[ACTOR]
      !!(e&&e.equal?(i.get_self)&&e.name=="GALAR_STOW_EDITION_LEADER"&&e.map_id==$game_map.map_id&&
        [e.x,e.y,e.trigger]==[17,10,0]&&e.list.equal?(i.instance_variable_get(:@list))&&@attest.call($game_map,e)==true)
    end
  end
  private_constant :Host
end
