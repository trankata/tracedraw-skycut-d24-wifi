Attribute VB_Name = "CameraCutMacros"
Option Explicit

Public Function ColorCfgFile() As String
    ColorCfgFile = Environ("HOME") & "/.config/cameracut/color_rules.ini"
End Function

Public Sub ReadMode(ByRef uc As Boolean, ByRef um As Boolean)
    Dim f As Integer, line As String, pos As Integer, k As String, v As String
    uc = False
    um = True
    On Error Resume Next
    Open ColorCfgFile For Input As #1
    If Err.Number <> 0 Then
        On Error GoTo 0
        Exit Sub
    End If
    On Error GoTo 0
    Do Until EOF(1)
        Line Input #1, line
        pos = InStr(line, "=")
        If pos > 0 Then
            k = LCase(Trim(Left(line, pos - 1)))
            v = Trim(Mid(line, pos + 1))
            If k = "use_colors" Then uc = (v = "1" Or LCase(v) = "true")
            If k = "use_machine_fs" Then um = (v = "1" Or LCase(v) = "true")
        End If
    Loop
    Close #1
End Sub

Public Sub SaveMode(ByVal uc As Boolean, ByVal um As Boolean)
    Dim f As Integer, line As String, rest As String, pos As Integer, k As String
    On Error Resume Next
    Open ColorCfgFile For Input As #1
    If Err.Number = 0 Then
        Do Until EOF(1)
            Line Input #1, line
            pos = InStr(line, "=")
            If pos > 0 Then
                k = LCase(Trim(Left(line, pos - 1)))
                If k <> "use_colors" And k <> "use_machine_fs" Then rest = rest & line & vbCrLf
            End If
        Loop
        Close #1
    End If
    On Error GoTo 0
    Open ColorCfgFile For Output As #1
    If uc Then Print #1, "use_colors=1" Else Print #1, "use_colors=0"
    If um Then Print #1, "use_machine_fs=1" Else Print #1, "use_machine_fs=0"
    If rest <> "" Then Print #1, rest;
    Close #1
End Sub

Public Sub ShowCameraCut()
    frmCameraCut.Show 0
End Sub

Public Sub AddCameraCutMarks(dist As Double, arm As Double, thick As Double, tri As Double)
    ActiveDocument.Unit = cdrMillimeter
    ActiveDocument.ReferencePoint = cdrBottomLeft
    Dim markLayer As Object, cutLayer As Object, printLayer As Object
    Dim sh As Object, cv As Object, sp As Object, mk As Object
    Dim x0 As Double, y0 As Double, x1 As Double, y1 As Double
    Dim has As Boolean

    Set markLayer = FL("Mark")
    If Not markLayer Is Nothing Then
        If markLayer.Shapes.Count > 0 Then
            MsgBox "Remove marks first."
            Exit Sub
        End If
    End If
    Set cutLayer = FL("Cut")
    If cutLayer Is Nothing Then
        MsgBox "No objects in Cut. Select paths and press Move to Cut first."
        Exit Sub
    End If

    has = False
    For Each sh In cutLayer.Shapes
        If sh.PositionX < x0 Or Not has Then x0 = sh.PositionX
        If sh.PositionY < y0 Or Not has Then y0 = sh.PositionY
        If sh.PositionX + sh.SizeWidth > x1 Or Not has Then x1 = sh.PositionX + sh.SizeWidth
        If sh.PositionY + sh.SizeHeight > y1 Or Not has Then y1 = sh.PositionY + sh.SizeHeight
        has = True
    Next sh
    If Not has Then
        MsgBox "No objects in Cut. Select paths and press Move to Cut first."
        Exit Sub
    End If

    Set markLayer = EL("Mark")
    Set cutLayer = EL("Cut")
    Set printLayer = EL("Print")
    OL markLayer, cutLayer, printLayer
    CL markLayer

    Dim left As Double, right As Double, bottom As Double, top As Double
    left = x0 - dist: right = x1 + dist
    bottom = y0 - dist: top = y1 + dist

    AL markLayer, left, top, 1, -1, arm, thick, "LMark TL"
    AL markLayer, right, top, -1, -1, arm, thick, "LMark TR"
    AL markLayer, left, bottom, 1, 1, arm, thick, "LMark BL"
    AL markLayer, right, bottom, -1, 1, arm, thick, "LMark BR"

    Set cv = Application.CreateCurve
    Set sp = cv.CreateSubPath((left + right) / 2 - tri / 2, bottom - tri)
    sp.AppendLineSegment (left + right) / 2 + tri / 2, bottom - tri
    sp.AppendLineSegment (left + right) / 2, bottom
    sp.Closed = True
    Set mk = markLayer.CreateCurve(cv)
    mk.Name = "TMark"
    mk.Fill.ApplyUniformFill Application.CreateRGBColor(0, 0, 0)
    mk.Outline.Width = 0

    markLayer.Visible = True
    markLayer.Printable = True
    cutLayer.Printable = False
    printLayer.Printable = True
End Sub



Public Sub CreateCameraCutLayers()
    Dim markLayer As Object, cutLayer As Object, printLayer As Object
    Set markLayer = EL("Mark")
    Set cutLayer = EL("Cut")
    Set printLayer = EL("Print")
    OL markLayer, cutLayer, printLayer
    markLayer.Visible = True
    markLayer.Printable = True
    cutLayer.Visible = True
    cutLayer.Printable = False
    printLayer.Visible = True
    printLayer.Printable = True
End Sub

Public Sub MoveSelectionToCut()
    Dim cutLayer As Object, sh As Object
    If ActiveSelectionRange.Count = 0 Then
        MsgBox "Select objects first."
        Exit Sub
    End If
    Set cutLayer = EL("Cut")
    For Each sh In ActiveSelectionRange
        sh.MoveToLayer cutLayer
    Next sh
End Sub

Public Sub RemoveCameraCutMarks()
    Dim markLayer As Object, cutLayer As Object
    Set markLayer = FL("Mark")
    If Not markLayer Is Nothing Then CL markLayer
    Set cutLayer = FL("Cut")
    If Not cutLayer Is Nothing Then cutLayer.Printable = True
End Sub

Private Sub AL(layer As Object, x As Double, y As Double, sx As Integer, sy As Integer, arm As Double, thick As Double, nm As String)
    Dim cv As Object, sp As Object, sh As Object
    Set cv = Application.CreateCurve
    Set sp = cv.CreateSubPath(x + sx * arm, y)
    sp.AppendLineSegment x, y
    sp.AppendLineSegment x, y + sy * arm
    Set sh = layer.CreateCurve(cv)
    sh.Name = nm
    sh.Fill.ApplyNoFill
    sh.Outline.Width = thick
    sh.Outline.Color = Application.CreateRGBColor(0, 0, 0)
End Sub

Sub OL(m, c, p)
    m.MoveAbove c
    m.MoveAbove p
    c.MoveAbove p
End Sub

Private Function FL(nm As String) As Object
    Dim l As Object
    For Each l In ActivePage.Layers
        If l.Name = nm Then
            Set FL = l
            Exit Function
        End If
    Next l
    Set FL = Nothing
End Function

Private Function EL(nm As String) As Object
    Dim l As Object
    Set l = FL(nm)
    If l Is Nothing Then Set l = ActivePage.CreateLayer(nm)
    l.Visible = True
    Set EL = l
End Function

Private Sub CL(layer As Object)
    Dim i As Long
    For i = layer.Shapes.Count To 1 Step -1
        layer.Shapes.Item(i).Delete
    Next i
End Sub
