# Detached host binding for the certified Wedgehurst candidate.
# Loading this file alone does not install hooks or modify game files.
require "digest"
require "json"

module BlueGalarStationLeonHost
  KEYS=%w[actor candidate_map_sha256 early_page_unchanged event installer late_page_empty
          late_page_through map mounted native readiness_digest role schema source_map_sha256 switch].sort.freeze

  def self.prepare(receipt:,receipt_pin:,city_sha:,readiness_pin:,witness:,rail:,isolated:)
    return nil unless receipt.is_a?(String) && receipt.bytesize.between?(1,4096) &&
      [receipt_pin,city_sha,readiness_pin].all?{|s|s.is_a?(String)&&s.match?(/\A[a-f0-9]{64}\z/)} &&
      Digest::SHA256.hexdigest(receipt)==receipt_pin && witness.respond_to?(:verify_role) &&
      rail.is_a?(Hash) && rail[:station_leon_release].is_a?(Proc) && isolated.is_a?(Proc) &&
      isolated.call==true
    r=JSON.parse(receipt)
    return nil unless r.is_a?(Hash) && r.keys.sort==KEYS &&
      r.values_at("schema","role","map","event","actor","switch")==[
        "mapid-galar-g02-station-leon-late-page-v1","city",7001,2,[14,41],"A"] &&
      r.values_at("candidate_map_sha256","readiness_digest")==[city_sha,readiness_pin] &&
      r["source_map_sha256"].is_a?(String) && r["source_map_sha256"].match?(/\A[a-f0-9]{64}\z/) &&
      r["source_map_sha256"]!=city_sha &&
      r.values_at("early_page_unchanged","late_page_empty","late_page_through")==[true,true,true] &&
      r.values_at("mounted","native","installer")==[false,false,false]
    pin=city_sha.dup.freeze
    release=rail.fetch(:station_leon_release)
    attest=->(map,sha){isolated.call==true && sha==pin && witness.verify_role(map,:town,7001,pin)==true}
    page_check=method(:signed_page_shape?).to_proc
    Scoped.new(pin,attest,page_check,release,isolated)
  rescue StandardError
    nil
  end

  # The asset witness attests the complete compiled map/role. This adds
  # an explicit stock-action shape check to the individual live event.
  def self.signed_page_shape?(actor)
    event=actor.instance_variable_get(:@event)
    return false unless defined?(RPG::Event) && event.is_a?(RPG::Event) &&
      [event.id,event.name,event.x,event.y]==[2,"GALAR_B01_LEON_STATION",14,41] &&
      event.pages.is_a?(Array) && event.pages.size==2
    early,late=event.pages
    c=late.condition
    early.through==false && early.graphic.character_name!="" &&
      late.through==true && late.trigger==0 && late.graphic.character_name=="" &&
      c.self_switch_valid==true && c.self_switch_ch=="A" &&
      !c.switch1_valid && !c.switch2_valid && !c.variable_valid &&
      late.list.is_a?(Array) && late.list.map(&:code)==[0]
  rescue StandardError
    false
  end

  class Scoped
    def initialize(pin,attest,pages,release,isolated)
      @pin,@attest,@pages,@release,@isolated=pin,attest,pages,release,isolated
    end

    def mount!
      return false if @attempted || @isolated.call!=true || !defined?(EventHandlers) ||
        !defined?(BlueGalarFirstRailPort) ||
        BlueGalarFirstRailPort.respond_to?(:attach_leon_entry_refresh!)==false
      @attempted=true
      return false unless BlueGalarFirstRailPort.install_leon_visibility!(
        city_sha:@pin, verify_pages:@pages,
        attest_city:->(map,sha){@active==true&&@attest.call(map,sha)==true},release:@release)
      @active=BlueGalarFirstRailPort.attach_leon_entry_refresh! == true
    end
  end
  private_constant :Scoped
end
