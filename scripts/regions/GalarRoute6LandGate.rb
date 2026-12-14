# Signed Route 6 land data; no battle/event hook is registered here.
module BlueGalarRoute6LandGate
  require "digest"
  require "json"

  def self.prepare(terrain:,terrain_pin:,combined:,combined_pin:,edition:,ledger:,
                   verify_map:,verify_step:,verify_actor:,terrain_tag:,armed:)
    return nil unless [:sword,:shield].include?(edition)&&ledger.respond_to?(:road_open?)&&
      [verify_map,verify_step,verify_actor,terrain_tag,armed].all?{|f|f.is_a?(Proc)}&&defined?(BlueGalarRoute6Story)
    habitat=read(terrain,terrain_pin)
    pack=read(combined,combined_pin)
    return nil unless habitat&&pack&&habitat["schema"]=="mapid-galar-g04-route6-signed-land-habitat-v1"&&
      pack["schema"]=="mapid-galar-g04-route6-grass-cast-combined-v1"&&
      habitat.values_at("map_reservation","dry_steps","native","encounters_active","mount_permitted")==[7016,97,false,false,false]&&
      pack.values_at("events","encounters_mounted","native","installer")==[4,false,false,false]&&
      habitat["bands"].is_a?(Hash)&&pack["bands"].is_a?(Hash)&&habitat["bands"].keys.sort==pack["bands"].keys.sort
    proof=habitat["bands"].to_h do |k,h|
      p=pack["bands"][k]
      cells=h["cells"]
      return nil unless k.match?(/\A[1-9][0-9]*\z/) && cells.is_a?(Array)&&cells.uniq.size==cells.size&&
        cells.all?{|pos|coord?(pos)}&&[h["role_sha256"],h["atlas_sha256"],p["candidate_sha256"]].all?{|x|hex?(x)}&&
        p["role_sha256"]==h["role_sha256"]&&p["atlas_sha256"]==h["atlas_sha256"]&&p["grass_cells"]==cells.size&&
        p["game_map_id"].nil?
      [k.to_i,{cells:cells.to_h{|xy|[xy.freeze,true]}.freeze,pins:p.values_at("candidate_sha256","role_sha256","atlas_sha256").map(&:freeze).freeze}.freeze]
    end.freeze
    count=proof.values.sum{|x|x[:cells].size}
    return nil unless count.positive?&&count==pack["grass_cells"]&&count==habitat["grass_cells"]
    Gate.new(proof,edition,ledger,verify_map,verify_step,verify_actor,terrain_tag,armed)
  rescue StandardError
    nil
  end
  def self.coord?(a);a.is_a?(Array)&&a.size==2&&a.all?{|n|n.is_a?(Integer)&&n.between?(0,127)};end
  def self.hex?(h);h.is_a?(String)&&h.match?(/\A[a-f0-9]{64}\z/);end
  def self.read(b,pin)
    return nil unless b.is_a?(String)&&b.bytesize.between?(1,30000)&&hex?(pin)&&Digest::SHA256.hexdigest(b)==pin
    v=JSON.parse(b)
    v if v.is_a?(Hash)
  end
  private_class_method :read,:hex?,:coord?

  class Gate
    def initialize(proof,edition,ledger,vm,vs,va,tag,armed)
      @proof,@edition,@ledger,@map,@step,@actor,@tag,@armed=proof,edition,ledger,vm,vs,va,tag,armed
    end
    def hidden_for(band,previous,receipt)
      pos=live_position
      return nil unless pos&&BlueGalarRoute6LandGate.send(:coord?,previous)&&
        previous.zip(pos).sum{|a,b|(a-b).abs}==1&&eligible?(band,pos)&&
        @step.call($game_map,$game_player,previous,pos,receipt)==true
      BlueGalarRoute6Story.land(@edition,:hidden)
    end
    def visible_for(band,cell,receipt)
      return nil unless live_position&&BlueGalarRoute6LandGate.send(:coord?,cell)&&eligible?(band,cell)&&
        @actor.call($game_map,$game_player,cell,receipt)==true
      BlueGalarRoute6Story.land(@edition,:visible)
    end
    private
    def live_position
      return nil unless @armed.call == true && (@ledger.road_open? == true) && $game_map && $game_player && $game_temp&&
        !$game_temp.in_battle&&!$game_temp.player_transferring
      [$game_player.x,$game_player.y].freeze
    end
    def eligible?(band,pos)
      row=@proof[band]
      row&&row[:cells][pos]&&@map.call($game_map,band,row[:pins])==true&&@tag.call($game_map,pos)==10
    end
  end
  private_constant :Gate
end
