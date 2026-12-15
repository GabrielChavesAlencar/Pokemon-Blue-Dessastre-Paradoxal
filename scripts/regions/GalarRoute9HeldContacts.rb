# Held adapter for original Route 9/Yell, Doctor, Marnie. This file never mounts itself.
require "digest"
require_relative "GalarRoute9WaterStory"
module BlueGalarRoute9HeldContacts
  PINS={}.freeze
  KINDS=[:yell_win,:doctor,:marnie_win].freeze
  NAMES={yell_win:"GALAR_R09_YELL",doctor:"GALAR_R09_DOCTOR",marnie_win:"GALAR_R09_MARNIE"}.freeze
  ROSTERS={yell_win:[BlueGalarRoute9WaterStory::YELL,BlueGalarRoute9WaterStory::YELL_TEAM].freeze,
           marnie_win:[BlueGalarRoute9WaterStory::MARNIE,BlueGalarRoute9WaterStory::MARNIE_TEAM].freeze}.freeze
  VECTORS={2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.transform_values(&:freeze).freeze

  def self.prepare(cohort:,map_sha:,contacts:,story:,owner:,land_bike:,verify:,scene:,outcome:)
    return nil unless cohort.is_a?(String)&&map_sha.is_a?(String)&&map_sha.match?(/\A[0-9a-f]{64}\z/)&&
      contacts.is_a?(Hash)&&contacts.keys.sort==KINDS.sort && story.respond_to?(:action)&&story.respond_to?(:ready_for?)&&
      [owner,land_bike,verify,scene,outcome].all?{|f|f.is_a?(Proc)}
    rows={}
    KINDS.each do |kind|
      v=contacts.fetch(kind)
      return nil unless v.is_a?(Array)&&v.length==6&&v.all?{|a|a.is_a?(Integer)}&&v[0]>0&&
        v[1,4].all?{|a|a>=0}&&VECTORS.key?(v[5])&&[v[1]-v[3],v[2]-v[4]]==VECTORS.fetch(v[5])
      rows[kind]=v.dup.freeze
    end
    return nil unless rows.values.map(&:first).uniq.length==3&&rows.values.map{|v|v[1,2]}.uniq.length==3
    digest=Digest::SHA256.hexdigest(["galar:route9:held-contacts:v1","7019",map_sha,*KINDS.map{|k|[k,*rows[k]].join(",")}].join("\n"))
    return nil unless PINS[cohort]==[map_sha,digest]
    Host.new(rows.freeze,map_sha,digest,story,owner,land_bike,verify,scene,outcome)
  end

  class Host
    def initialize(rows,map_sha,digest,story,owner,bike,verify,scene,outcome)
      @rows,@map_sha,@digest,@story,@owner,@bike,@verify,@scene,@outcome=rows,map_sha,digest,story,owner,bike,verify,scene,outcome
    end

    # Return a local story receipt only. No item, badge, warp or engine Surf API.
    def offer(kind,i)
      return false unless KINDS.include?(kind)&&!@busy&&@story.ready_for?(kind)==true
      o=identity
      a=o&&contact(kind,i)
      return false unless a&&@verify.call(kind,a,@map_sha,@digest,o)==true
      @busy=true
      begin
        common={owner:o[2],starter:o[3],map:BlueGalarRoute9WaterStory::ROUTE,
          contact_id:a.id,source_digest:@digest}
        if kind==:doctor
          return false unless @bike.call(o[0])==true&&@scene.call(kind,a,i,o)==:doctor_completed
          result={checked_existing_land_bike:true}
        else
          key,team=ROSTERS.fetch(kind)
          b=@outcome.call(kind,key,team,a,i,o)
          return false unless b.is_a?(Hash)&&b.values_at(:result,:trainer,:roster,:native_trainer_battle)==[1,key,team,true]
          result={result:1,trainer:key,roster:team,native_trainer_battle:true}
        end
        return false unless identity==o&&contact(kind,i).equal?(a)&&@story.ready_for?(kind)==true&&
          @verify.call(kind,a,@map_sha,@digest,o)==true&&(kind!=:doctor||@bike.call(o[0])==true)
        @story.action(kind,common.merge(result).freeze)==true
      ensure
        @busy=false
      end
    end

    private
    def identity
      o=@owner.call
      return nil unless o.is_a?(Array)&&o.length==4&&$PokemonGlobal&&$player&&
        o[0].equal?($PokemonGlobal)&&o[1].equal?($player)&&o[2]==$player.id&&o[3].is_a?(Integer)
      o.dup.freeze
    end
    def contact(kind,i)
      g=$game_map
      return nil unless g&&g.map_id==BlueGalarRoute9WaterStory::ROUTE&&$game_player&&$game_system&&$game_temp&&
        !$game_temp.in_battle&&!$game_temp.player_transferring&&i&&i.equal?($game_system.map_interpreter)&&i.running?
      event,x,y,sx,sy,face=@rows.fetch(kind)
      a=g.events[event]
      return nil unless a&&a.equal?(i.get_self)&&a.id==event&&a.name==NAMES.fetch(kind)&&
        a.map_id==g.map_id&&[a.x,a.y,a.trigger]==[x,y,0]&&
        [$game_player.x,$game_player.y,$game_player.direction]==[sx,sy,face]&&
        a.list.equal?(i.instance_variable_get(:@list))
      a
    end
  end
  private_constant :Host
end
