# This guard must be in place before the preview encounter provider checks the world.
module MapIDWestGate
  IDS = [653,654,655].freeze
  NAMES = IDS.to_h { |id| [id,load_data("Data/MapInfos.rxdata").fetch(id).name] }.freeze
  def exact_world?(index)
    return false unless index.is_a?(Hash) && NAMES.all? { |id,name| index[id]&.name == name }
    super(index.reject { |id,_| IDS.include?(id) })
  end
end
BlueMapIDRegionalPrologue.singleton_class.prepend(MapIDWestGate)
