# Only for the isolated Windows rail candidate. Never require from the
# installed title. The host supplies both original-map and final-world audits.
require "json"
require "digest"

module BlueGalarRailRuntimeBinding
  STOCK="ff6091b23603b3298ad72a7584b02a51e1d01c0e".freeze
  ACTIONS={town_entry:7300,town_exit:7301,ride_out:7302,ride_back:7303,
           trail_exit:7304,trail_entry:7305}.freeze
  TARGETS=[7023,7038,7099].freeze

  def self.prepare(witness:,rail_port:,station_host:,stock_audit:,stock_audit_pin:,verify_world:,isolated:)
    return nil unless witness.is_a?(Hash)&&witness[:maps].is_a?(Hash)&&
      witness[:attest].is_a?(Proc)&&hex?(witness[:digest])&&
      rail_port.is_a?(Hash)&&[:same_starter,:legitimate_band].all?{|k|rail_port[k].is_a?(Proc)}&&
      station_host.respond_to?(:mount!)&&stock_audit.is_a?(String)&&stock_audit.bytesize.between?(1,4096)&&
      hex?(stock_audit_pin)&&Digest::SHA256.hexdigest(stock_audit)==stock_audit_pin&&
      verify_world.is_a?(Proc)&&isolated.is_a?(Proc)&&isolated.call==true&&
      defined?(BlueGalarFirstRailJourney)
    r=JSON.parse(stock_audit)
    return nil unless r["schema"]=="mapid-galar-g02-stock-rail-audit-v1"&&r["stock_commit"]==STOCK&&
      r["wild_hall_production_id"].nil?&&r["wild_hall_qa_only"]==7099&&r["checked_peer_ids"]==TARGETS&&
      hex?(r["inventory_sha256"])&&r["stock_maps"].is_a?(Integer)&&r["stock_maps"]==207&&
      r["transfer_commands"].is_a?(Integer)&&r["transfer_commands"]==1123&&
      r.values_at("stock_fixed_transfers_complete","candidate_world_scan_required","dynamic_script_transfers_claimed",
        "installer","native","mounted")==[true,true,false,false,false,false]&&
      verify_world.call(witness[:maps],witness[:digest])==true
    Binding.new(witness,rail_port,station_host,verify_world,isolated)
  rescue StandardError
    nil
  end

  def self.hex?(s);s.is_a?(String)&&s.match?(/\A[a-f0-9]{64}\z/);end
  private_class_method :hex?

  class Binding
    def initialize(w,port,station,world,isolated)
      @w,@port,@station,@world,@isolated=w,port,station,world,isolated
      @published=false
    end

    # A reviewed generated host may expose one digest only inside its
    # scratch process; the repository's stock PINS remains empty.
    # No asynchronous window with an enabled travel Action on partial boot.
    def mount!(revision:)
      return false if @started||@isolated.call!=true||revision!=@w[:digest]||
        @world.call(@w[:maps],revision)!=true||
        BlueGalarFirstRailJourney::PINS != {revision=>revision}
      @started=true
      allows=-> { @published==true && @isolated.call==true }
      cmd=BlueGalarFirstRailJourney.configure!(revision:revision,maps:@w[:maps],actions:ACTIONS,
        attest_map:->(map,role,pin){allows.call&&@w[:attest].call(map,role,pin)==true},
        same_starter:->(meta){@port[:same_starter].call(meta) if allows.call},
        legitimate_band:->(meta){allows.call&&@port[:legitimate_band].call(meta)==true})
      return false unless cmd&&BlueGalarFirstRailJourney.install_observer! == true
      return false unless @station.mount! == true
      @published=true
    rescue StandardError
      false
    end
  end
  private_constant :Binding
end
