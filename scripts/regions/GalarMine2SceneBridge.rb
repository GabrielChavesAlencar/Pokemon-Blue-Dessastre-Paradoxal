# Bede, Team Yell, Kabu and independent trainer requests on the signed Mine 2.
# Only the genuine battle/cutscene observer can provide an accepted result.
module BlueGalarMine2SceneBridge
  MID=7027
  PINS={}.freeze
  MINED={
    bede:[7370,20,12],francis:[7371,30,18],yvonne:[7372,24,24],
    yell:[7373,19,28],kabu:[7374,28,44],vincent:[7375,34,36]
  }.transform_values(&:freeze).freeze
  OPTIONAL={francis:[[:CARKOL,21]],yvonne:[[:ROGGENROLA,20],[:TIMBURR,21]],
    vincent:[[:DRILBUR,22],[:ONIX,23]]}.transform_values{|r|r.map(&:freeze).freeze}.freeze
  DIR={2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.transform_values(&:freeze).freeze

  def self.prepare(revision:,pin:,seats:,story:,owner:,attest_map:,drive:,attest_result:,enabled:)
    return nil if @active||!PINS.key?(revision)||!pin.is_a?(String)||!pin.match?(/\A[a-f0-9]{64}\z/)||
      !seats.is_a?(Hash)||seats.keys.sort!=MINED.keys.sort||
      ![:next_event,:observe].all?{|name|story.respond_to?(name)}||
      ![owner,attest_map,drive,attest_result,enabled].all?{|f|f.is_a?(Proc)}||enabled.call!=true
    rows=seats.to_h do |key,row|
      a,b,c=MINED.fetch(key)
      return nil unless row.is_a?(Hash)&&row.keys.sort==[:id,:action,:stand,:face,:sprite_role].sort&&
        [row[:id],*row[:action]]==[a,b,c]&&row[:stand].is_a?(Array)&&row[:stand].size==2&&
        row[:stand].all?{|n|n.is_a?(Integer)&&n>=0}&&DIR.key?(row[:face])&&
        row[:stand].zip(DIR[row[:face]]).map{|u,v|u+v}==row[:action]&&row[:sprite_role].is_a?(String)&&
        row[:sprite_role].match?(/\ABlueGalar[A-Za-z0-9]+QA\z/)
      [key,row.to_h{|k,v|[k,v.is_a?(Array)||v.is_a?(String) ? v.dup.freeze : v]}.freeze]
    end.freeze
    sig=rows.sort.map{|key,row|[key,row[:id],*row[:action],*row[:stand],row[:face],row[:sprite_role]].join(",")}
    return nil unless BlueGalarRailEngineEnvelope.sha256((["galar:mine2:scenes:v1",pin]+sig).join("\n"))==PINS[revision]
    Scenes.new(pin.dup.freeze,rows,story,owner,attest_map,drive,attest_result,enabled)
  rescue StandardError
    nil
  end
  def self.publish!(binding)
    return false if @active||!binding.is_a?(Scenes)
    @active=binding
    true
  end
  def self.active;@active;end

  class Scenes
    def initialize(pin,seats,story,owner,map,drive,result,enabled)
      @pin,@seats,@story,@owner,@map,@drive,@result,@enabled=pin,seats,story,owner,map,drive,result,enabled
    end
    def talk!(key,i)
      who=identity
      return false if @busy||!who||!@seats.key?(key)||!contact(key,i)
      return false unless OPTIONAL.key?(key)||@story.next_event==key
      request={map:MID,owner:who[2],starter:who[3],scene:key,event:@seats[key][:id],interpreter:i,
               optional_roster:OPTIONAL[key],token:Object.new}.freeze
      @busy=true
      begin
        receipt=@drive.call(request)
        return false unless identity==who&&contact(key,i)&&receipt.is_a?(Hash)&&
          receipt[:request].equal?(request)&&receipt.values_at(:map,:owner,:starter)==[MID,who[2],who[3]]&&
          @result.call(request,receipt,who)==true
        if OPTIONAL.key?(key)
          # Optional trainer progress belongs to their stock battle page, not
          # to the required Bede/Yell/Kabu campaign ledger.
          return receipt[:native_battle]==true && receipt[:opponent]==key
        end
        @story.observe(key,receipt)==true
      ensure
        @busy=false
      end
    end

    private
    def identity
      o=@owner.call
      return nil unless @enabled.call==true&&o.is_a?(Array)&&o.size==4&&$PokemonGlobal&&$player&&
        o[0].equal?($PokemonGlobal)&&o[1].equal?($player)&&o[2]==$player.id&&o[3].is_a?(Integer)&&
        $game_map&&$game_map.map_id==MID&&@map.call($game_map,MID,@pin)==true
      o.dup.freeze
    end
    def contact(key,i)
      return false unless i&&$game_system&&i.equal?($game_system.map_interpreter)&&i.running?&&$game_player&&
        $game_temp&&!$game_temp.in_battle&&!$game_temp.player_transferring
      row=@seats.fetch(key);e=i.get_self
      e&&e.map_id==MID&&e.id==row[:id]&&e.trigger==0&&
        e.name=="GALAR_MINE2_STORY_"+key.to_s.upcase&&e.character_name==row[:sprite_role]&&
        [e.x,e.y]==row[:action]&&$game_map.events[e.id].equal?(e)&&
        e.list.equal?(i.instance_variable_get(:@list))&&
        [$game_player.x,$game_player.y,$game_player.direction]==[*row[:stand],row[:face]]
    end
  end
  private_constant :Scenes
end
